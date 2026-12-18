import os
import shutil
from typing import Optional
from fastapi import (
    APIRouter, Depends, HTTPException, status, Request,
    UploadFile, File, Form, Header, Response
)
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role, get_client_ip
from app.models.all_models import (
    Document, DocumentStatus, VerificationPath, ExtractedField,
    User, UserRole, Application
)
from app.schemas.schemas import DocumentResponse, FieldOverrideRequest
from app.services.document_service import process_document_upload
from app.interfaces.file_storage import get_file_storage
from app.services.audit_service import log_audit_event

router = APIRouter(prefix="/documents", tags=["Documents"])

# Chunk temporary storage map for resumable uploads
_upload_chunks = {}

@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    request: Request,
    application_id: int = Form(...),
    doc_type: str = Form(...),
    verification_path: str = Form("AUTOMATED"),
    file: UploadFile = File(...),
    x_bypass_min_size: Optional[str] = Header(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ip = get_client_ip(request)
    file_bytes = await file.read()
    filename = file.filename or f"doc_{doc_type}.pdf"

    allow_min_bypass = (x_bypass_min_size == "true")

    doc = process_document_upload(
        db=db,
        application_id=application_id,
        doc_type_str=doc_type,
        verification_path_str=verification_path,
        file_bytes=file_bytes,
        original_filename=filename,
        user=current_user,
        ip_address=ip,
        allow_min_size_bypass=allow_min_bypass
    )

    return doc

@router.post("/upload-chunk")
async def upload_chunk(
    upload_id: str = Form(...),
    chunk_index: int = Form(...),
    total_chunks: int = Form(...),
    application_id: int = Form(...),
    doc_type: str = Form(...),
    filename: str = Form(...),
    chunk: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Resumable / Chunked upload handler."""
    chunk_bytes = await chunk.read()
    if upload_id not in _upload_chunks:
        _upload_chunks[upload_id] = {}

    _upload_chunks[upload_id][chunk_index] = chunk_bytes

    if len(_upload_chunks[upload_id]) == total_chunks:
        # Assemble chunks
        full_content = b"".join([_upload_chunks[upload_id][i] for i in range(total_chunks)])
        del _upload_chunks[upload_id]

        doc = process_document_upload(
            db=db,
            application_id=application_id,
            doc_type_str=doc_type,
            verification_path_str="AUTOMATED",
            file_bytes=full_content,
            original_filename=filename,
            user=current_user
        )
        return {"status": "COMPLETE", "document_id": doc.id}

    progress = int((len(_upload_chunks[upload_id]) / total_chunks) * 100)
    return {"status": "UPLOADING", "progress": progress}

@router.get("/{id}/download")
def download_document(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    doc = db.query(Document).filter(Document.id == id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    storage = get_file_storage()
    try:
        content = storage.read_file(doc.storage_key)
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"File not found on storage: {str(e)}")

    return Response(
        content=content,
        media_type=doc.mime_type,
        headers={"Content-Disposition": f'inline; filename="{doc.original_filename}"'}
    )

@router.post("/{id}/manual-verify")
def manual_verify_document(
    id: int,
    request: Request,
    status_update: str = Form(...),  # VERIFIED, NEEDS_MANUAL_REVIEW, FLAGGED, REJECTED
    remarks: Optional[str] = Form(None),
    current_user: User = Depends(require_role(["OFFICER", "ADMIN"])),
    db: Session = Depends(get_db)
):
    ip = get_client_ip(request)
    doc = db.query(Document).filter(Document.id == id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    try:
        new_status = DocumentStatus(status_update.upper())
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid document status update")

    doc.status = new_status
    doc.verification_path = VerificationPath.MANUAL
    db.commit()
    db.refresh(doc)

    log_audit_event(
        db=db,
        action="MANUAL_DOCUMENT_VERIFY",
        resource_type="DOCUMENT",
        resource_id=str(doc.id),
        user=current_user,
        ip_address=ip,
        details={"status": new_status.value, "remarks": remarks}
    )

    return {"message": "Document verification status updated successfully", "status": doc.status.value}

@router.post("/field/{field_id}/override")
def override_extracted_field(
    field_id: int,
    req: FieldOverrideRequest,
    request: Request,
    current_user: User = Depends(require_role(["OFFICER", "ADMIN"])),
    db: Session = Depends(get_db)
):
    ip = get_client_ip(request)
    field = db.query(ExtractedField).filter(ExtractedField.id == field_id).first()
    if not field:
        raise HTTPException(status_code=404, detail="Extracted field not found")

    old_val = field.field_value_raw
    field.is_overridden = True
    field.overridden_value = req.overridden_value.strip()
    field.overridden_by_user_id = current_user.id
    db.commit()

    log_audit_event(
        db=db,
        action="FIELD_OVERRIDE",
        resource_type="EXTRACTED_FIELD",
        resource_id=str(field.id),
        user=current_user,
        ip_address=ip,
        details={
            "field_name": field.field_name,
            "old_value": old_val,
            "new_value": req.overridden_value,
            "reason": req.reason
        }
    )

    return {"message": "Field override applied successfully", "field_name": field.field_name, "value": field.overridden_value}
