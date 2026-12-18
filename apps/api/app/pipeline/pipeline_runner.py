from datetime import datetime, timezone
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.models.all_models import (
    Document, DocumentStatus, ExtractedField, Application,
    ApplicationStatus, User
)
from app.interfaces.file_storage import get_file_storage
from app.interfaces.ocr_provider import get_ocr_provider
from app.pipeline.extractor import classify_document, extract_structured_fields
from app.pipeline.authenticity import (
    check_pdf_tamper_heuristics, perform_cross_document_checks,
    validate_pan_format, validate_gstin_checksum
)
from app.core.security import encrypt_field
from app.services.audit_service import log_audit_event

def run_document_scan_pipeline(db: Session, document_id: int) -> Document:
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise ValueError(f"Document {document_id} not found")

    # Update status to SCANNING
    doc.status = DocumentStatus.SCANNING
    db.commit()

    storage = get_file_storage()
    ocr = get_ocr_provider()

    try:
        file_bytes = storage.read_file(doc.storage_key)
    except Exception as e:
        doc.status = DocumentStatus.NEEDS_MANUAL_REVIEW
        db.commit()
        return doc

    # 1. OCR Extraction
    ocr_result = ocr.extract_text(file_bytes, doc.original_filename)
    text = ocr_result.text

    # 2. Tamper Heuristics Check
    tamper_flags = check_pdf_tamper_heuristics(ocr_result.metadata)

    # 3. Structured Field Extraction
    extracted_fields_dict = extract_structured_fields(doc.doc_type, text)

    # Clear previous extracted fields
    db.query(ExtractedField).filter(ExtractedField.document_id == doc.id).delete()

    min_confidence = 1.0
    for field_name, item in extracted_fields_dict.items():
        raw_val = item["raw"]
        masked_val = item["masked"]
        conf = item["confidence"]
        min_confidence = min(min_confidence, conf)

        # Encrypt PAN or sensitive values
        enc_val = encrypt_field(raw_val) if field_name in ["pan_number", "account_number"] else None

        ef = ExtractedField(
            document_id=doc.id,
            field_name=field_name,
            field_value_raw=raw_val,
            field_value_masked=masked_val,
            field_value_encrypted=enc_val,
            confidence_score=conf,
            page_number=item.get("page", 1)
        )
        db.add(ef)

    # 4. Status determination
    if tamper_flags:
        doc.status = DocumentStatus.FLAGGED
    elif min_confidence < 0.75 or len(extracted_fields_dict) == 0:
        doc.status = DocumentStatus.NEEDS_MANUAL_REVIEW
    else:
        doc.status = DocumentStatus.VERIFIED

    doc.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(doc)

    log_audit_event(
        db=db,
        action="AUTOMATED_SCAN_COMPLETE",
        resource_type="DOCUMENT",
        resource_id=str(doc.id),
        details={
            "doc_type": doc.doc_type.value,
            "status": doc.status.value,
            "extracted_fields_count": len(extracted_fields_dict),
            "tamper_flags": tamper_flags,
            "min_confidence": min_confidence
        }
    )
    return doc

def run_application_cross_consistency_pipeline(db: Session, application_id: int) -> List[Dict[str, Any]]:
    """Runs cross-document verification across all uploaded docs of an application."""
    app = db.query(Application).filter(Application.id == application_id).first()
    if not app:
        return []

    data_map = {}
    for doc in app.documents:
        field_dict = {}
        for ef in doc.extracted_fields:
            field_dict[ef.field_name] = ef.field_value_raw
        data_map[doc.doc_type.value] = field_dict

    cross_results = perform_cross_document_checks(data_map)
    return cross_results
