import uuid
from datetime import datetime, timezone
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.all_models import (
    Application, Company, Document, DocumentType, DocumentStatus,
    ApplicationStatus, ApplicationStatusHistory, User, UserRole,
    VerificationPath, AIRecommendation
)
from app.schemas.schemas import ApplicationCreate, CompanyCreate
from app.core.security import encrypt_field, mask_pan, mask_gstin
from app.services.audit_service import log_audit_event

MANDATORY_DOC_TYPES = {
    DocumentType.ITR,
    DocumentType.PAN,
    DocumentType.GST,
    DocumentType.CIBIL,
    DocumentType.BANK_STATEMENT
}

def generate_application_number(db: Session) -> str:
    count = db.query(Application).count() + 1
    year = datetime.now(timezone.utc).year
    return f"LV-{year}-{count:04d}"

def create_application(
    db: Session,
    data: ApplicationCreate,
    applicant: User,
    ip_address: str = "127.0.0.1"
) -> Application:
    # 1. Create or link Company
    company = Company(
        user_id=applicant.id,
        legal_name=data.company.legal_name.strip(),
        trade_name=data.company.trade_name.strip() if data.company.trade_name else None,
        pan_encrypted=encrypt_field(data.company.pan.strip().upper()),
        gstin=data.company.gstin.strip().upper(),
        cin=data.company.cin.strip().upper() if data.company.cin else None,
        industry=data.company.industry.strip(),
        incorporation_date=data.company.incorporation_date.strip(),
        registered_address=data.company.registered_address.strip(),
        annual_turnover=data.company.annual_turnover
    )
    db.add(company)
    db.flush()

    # 2. Create Application in DRAFT status
    app_num = generate_application_number(db)
    application = Application(
        application_number=app_num,
        company_id=company.id,
        applicant_user_id=applicant.id,
        loan_amount=data.loan_amount,
        tenure_months=data.tenure_months,
        industry_sector=data.industry_sector,
        purpose=data.purpose,
        current_status=ApplicationStatus.DRAFT
    )
    db.add(application)
    db.flush()

    # Log initial status history
    history = ApplicationStatusHistory(
        application_id=application.id,
        from_status="NONE",
        to_status=ApplicationStatus.DRAFT.value,
        changed_by_user_id=applicant.id,
        reason="Initial application draft created via Wizard"
    )
    db.add(history)
    db.commit()
    db.refresh(application)

    log_audit_event(
        db=db,
        action="CREATE_APPLICATION",
        resource_type="APPLICATION",
        resource_id=str(application.id),
        user=applicant,
        ip_address=ip_address,
        details={
            "application_number": application.application_number,
            "company_name": company.legal_name,
            "loan_amount": application.loan_amount
        }
    )
    return application

def validate_submission_eligibility(application: Application) -> Tuple[bool, List[str]]:
    """Checks that all 5 mandatory documents have been uploaded."""
    uploaded_types = {doc.doc_type for doc in application.documents if doc.status != DocumentStatus.NOT_UPLOADED}
    missing = [doc_type.value for doc_type in MANDATORY_DOC_TYPES if doc_type not in uploaded_types]
    if missing:
        return False, missing
    return True, []

def submit_application(
    db: Session,
    application_id: int,
    user: User,
    ip_address: str = "127.0.0.1"
) -> Application:
    app = db.query(Application).filter(Application.id == application_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    # Object-level authorization
    if user.role == UserRole.CUSTOMER and app.applicant_user_id != user.id:
        raise HTTPException(status_code=403, detail="Unauthorized access to this application")

    if app.current_status != ApplicationStatus.DRAFT:
        raise HTTPException(status_code=400, detail=f"Cannot submit application in '{app.current_status.value}' state.")

    # Validate 5 mandatory documents
    is_eligible, missing = validate_submission_eligibility(app)
    if not is_eligible:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"All 5 documents are mandatory. Missing: {', '.join(missing)}"
        )

    # Transition to SUBMITTED
    prev_status = app.current_status.value
    app.current_status = ApplicationStatus.SUBMITTED
    app.updated_at = datetime.now(timezone.utc)

    history = ApplicationStatusHistory(
        application_id=app.id,
        from_status=prev_status,
        to_status=ApplicationStatus.SUBMITTED.value,
        changed_by_user_id=user.id,
        reason="All mandatory documents uploaded; application submitted for NBFC verification."
    )
    db.add(history)
    db.commit()
    db.refresh(app)

    log_audit_event(
        db=db,
        action="SUBMIT_APPLICATION",
        resource_type="APPLICATION",
        resource_id=str(app.id),
        user=user,
        ip_address=ip_address,
        details={"status": app.current_status.value}
    )
    return app
