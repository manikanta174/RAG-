import os
import hashlib
import uuid
from datetime import datetime, timezone
from typing import Tuple, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status, UploadFile

from app.core.config import settings
from app.models.all_models import (
    Document, DocumentType, DocumentStatus, VerificationPath,
    Application, User, UserRole, ApplicationStatus
)
from app.interfaces.file_storage import get_file_storage, validate_magic_bytes, scan_for_viruses
from app.services.audit_service import log_audit_event

def process_document_upload(
    db: Session,
    application_id: int,
    doc_type_str: str,
    verification_path_str: str,
    file_bytes: bytes,
    original_filename: str,
    user: User,
    ip_address: str = "127.0.0.1",
    allow_min_size_bypass: bool = False
) -> Document:
    # 1. Verify Application exists and user has access
    app = db.query(Application).filter(Application.id == application_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    if user.role == UserRole.CUSTOMER and app.applicant_user_id != user.id:
        raise HTTPException(status_code=403, detail="Unauthorized access to this application")

    # 2. Validate Doc Type
    try:
        doc_type = DocumentType(doc_type_str.upper())
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid document type '{doc_type_str}'. Allowed: {[dt.value for dt in DocumentType]}"
        )

    # 3. Validate Verification Path
    v_path_str = verification_path_str.upper() if verification_path_str else "AUTOMATED"
    try:
        verification_path = VerificationPath(v_path_str)
    except ValueError:
        verification_path = VerificationPath.AUTOMATED

    # 4. Validate File Size per SRS (MIN_FILE_MB to MAX_FILE_MB)
    size_bytes = len(file_bytes)
    size_mb = size_bytes / (1024 * 1024)
    min_bytes = settings.MIN_FILE_MB * 1024 * 1024
    max_bytes = settings.MAX_FILE_MB * 1024 * 1024

    if not allow_min_size_bypass and size_bytes < min_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size ({size_mb:.2f} MB) is below the minimum required limit of {settings.MIN_FILE_MB} MB per the SRS specification."
        )

    if size_bytes > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size ({size_mb:.2f} MB) exceeds the maximum allowed limit of {settings.MAX_FILE_MB} MB per the SRS specification."
        )

    # 5. Magic Bytes & MIME validation
    is_valid_magic, ext_or_err = validate_magic_bytes(file_bytes, original_filename)
    if not is_valid_magic:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Security validation failed: {ext_or_err}"
        )
    file_ext = ext_or_err

    # 6. ClamAV Virus Scan Hook
    is_clean, scan_status = scan_for_viruses(file_bytes, original_filename)
    if not is_clean:
        log_audit_event(
            db=db,
            action="VIRUS_DETECTED",
            resource_type="DOCUMENT",
            resource_id=original_filename,
            user=user,
            ip_address=ip_address,
            details={"virus_status": scan_status, "filename": original_filename}
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Security alert: Malicious content detected ({scan_status}). File rejected."
        )

    # 7. Checksum & Storage Key
    sha256 = hashlib.sha256(file_bytes).hexdigest()
    storage_key = f"applications/{app.id}/{doc_type.value.lower()}_{uuid.uuid4().hex[:8]}.{file_ext}"

    # 8. Store File
    storage = get_file_storage()
    storage.save_file(file_bytes, storage_key)

    # 9. Upsert Document Record
    existing_doc = db.query(Document).filter(
        Document.application_id == app.id,
        Document.doc_type == doc_type
    ).first()

    initial_status = DocumentStatus.UPLOADED
    if verification_path == VerificationPath.AUTOMATED:
        initial_status = DocumentStatus.UPLOADED

    if existing_doc:
        existing_doc.original_filename = original_filename
        existing_doc.storage_key = storage_key
        existing_doc.mime_type = f"application/{file_ext}" if file_ext == "pdf" else f"image/{file_ext}"
        existing_doc.file_size_bytes = size_bytes
        existing_doc.sha256_checksum = sha256
        existing_doc.verification_path = verification_path
        existing_doc.status = initial_status
        existing_doc.virus_scan_status = scan_status
        existing_doc.upload_ip = ip_address
        existing_doc.updated_at = datetime.now(timezone.utc)
        doc = existing_doc
    else:
        doc = Document(
            application_id=app.id,
            doc_type=doc_type,
            original_filename=original_filename,
            storage_key=storage_key,
            mime_type=f"application/{file_ext}" if file_ext == "pdf" else f"image/{file_ext}",
            file_size_bytes=size_bytes,
            sha256_checksum=sha256,
            verification_path=verification_path,
            status=initial_status,
            virus_scan_status=scan_status,
            upload_ip=ip_address
        )
        db.add(doc)

    db.commit()
    db.refresh(doc)

    log_audit_event(
        db=db,
        action="DOCUMENT_UPLOADED",
        resource_type="DOCUMENT",
        resource_id=str(doc.id),
        user=user,
        ip_address=ip_address,
        details={
            "application_id": app.id,
            "doc_type": doc.doc_type.value,
            "verification_path": verification_path.value,
            "filename": original_filename,
            "size_bytes": size_bytes,
            "checksum": sha256
        }
    )

    return doc
