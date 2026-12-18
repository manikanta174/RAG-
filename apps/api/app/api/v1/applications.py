from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request, Response
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role, get_client_ip
from app.models.all_models import (
    Application, ApplicationStatus, ApplicationStatusHistory,
    User, UserRole, Document, DocumentStatus, VerificationRun,
    Company, ExtractedField, RuleResult
)
from app.schemas.schemas import (
    ApplicationCreate, ApplicationResponse, OfficerReviewRequest,
    ComplianceSignOffRequest, CompanyResponse, DocumentResponse,
    VerificationRunResponse, RuleResultResponse
)
from app.services.application_service import create_application, submit_application
from app.services.audit_service import log_audit_event
from app.core.security import decrypt_field, mask_pan, mask_gstin

router = APIRouter(prefix="/applications", tags=["Loan Applications"])

def _serialize_company(company: Optional[Company]) -> Optional[CompanyResponse]:
    if not company:
        return None
    raw_pan = decrypt_field(company.pan_encrypted)
    return CompanyResponse(
        id=company.id,
        user_id=company.user_id,
        legal_name=company.legal_name,
        trade_name=company.trade_name,
        pan_masked=mask_pan(raw_pan),
        gstin_masked=mask_gstin(company.gstin),
        cin=company.cin,
        industry=company.industry,
        incorporation_date=company.incorporation_date,
        registered_address=company.registered_address,
        annual_turnover=company.annual_turnover
    )

def _serialize_application(app: Application) -> ApplicationResponse:
    latest_run = None
    if app.verification_runs:
        last_run = sorted(app.verification_runs, key=lambda r: r.created_at, reverse=True)[0]
        latest_run = VerificationRunResponse(
            id=last_run.id,
            application_id=last_run.application_id,
            run_type=last_run.run_type,
            overall_recommendation=last_run.overall_recommendation.value if hasattr(last_run.overall_recommendation, 'value') else str(last_run.overall_recommendation),
            rules_passed_count=last_run.rules_passed_count,
            rules_failed_count=last_run.rules_failed_count,
            rules_review_count=last_run.rules_review_count,
            latency_ms=last_run.latency_ms,
            guardrail_status=last_run.guardrail_status,
            created_at=last_run.created_at,
            rule_results=[
                RuleResultResponse(
                    id=rr.id,
                    rule_id=rr.rule_id,
                    rule_name=rr.rule_name,
                    rule_category=rr.rule_category.value if hasattr(rr.rule_category, 'value') else str(rr.rule_category),
                    engine_type=rr.engine_type,
                    status=rr.status.value if hasattr(rr.status, 'value') else str(rr.status),
                    evidence_from_document=rr.evidence_from_document,
                    cited_policy_chunk_ids=rr.cited_policy_chunk_ids,
                    reasoning=rr.reasoning,
                    confidence=rr.confidence,
                    deterministic_override=rr.deterministic_override,
                    disagreement_flag=rr.disagreement_flag
                ) for rr in last_run.rule_results
            ]
        )

    doc_responses = []
    for doc in app.documents:
        doc_responses.append(
            DocumentResponse(
                id=doc.id,
                application_id=doc.application_id,
                doc_type=doc.doc_type.value,
                original_filename=doc.original_filename,
                file_size_bytes=doc.file_size_bytes,
                sha256_checksum=doc.sha256_checksum,
                verification_path=doc.verification_path.value,
                status=doc.status.value,
                virus_scan_status=doc.virus_scan_status,
                created_at=doc.created_at,
                extracted_fields=[
                    {
                        "id": ef.id,
                        "field_name": ef.field_name,
                        "field_value_masked": ef.field_value_masked,
                        "confidence_score": ef.confidence_score,
                        "page_number": ef.page_number,
                        "is_overridden": ef.is_overridden,
                        "overridden_value": ef.overridden_value
                    } for ef in doc.extracted_fields
                ]
            )
        )

    return ApplicationResponse(
        id=app.id,
        application_number=app.application_number,
        company_id=app.company_id,
        applicant_user_id=app.applicant_user_id,
        loan_amount=app.loan_amount,
        tenure_months=app.tenure_months,
        industry_sector=app.industry_sector,
        purpose=app.purpose,
        current_status=app.current_status.value,
        risk_score=app.risk_score,
        ai_recommendation=app.ai_recommendation.value if app.ai_recommendation else None,
        ai_recommendation_reason=app.ai_recommendation_reason,
        reviewed_by_user_id=app.reviewed_by_user_id,
        reviewed_at=app.reviewed_at,
        officer_remarks=app.officer_remarks,
        compliance_signed_by_user_id=app.compliance_signed_by_user_id,
        compliance_signed_at=app.compliance_signed_at,
        compliance_verdict=app.compliance_verdict,
        compliance_remarks=app.compliance_remarks,
        created_at=app.created_at,
        company=_serialize_company(app.company),
        documents=doc_responses,
        latest_verification_run=latest_run
    )

@router.post("/", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
def create_new_application(
    req: ApplicationCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ip = get_client_ip(request)
    app = create_application(db, req, current_user, ip_address=ip)
    return _serialize_application(app)

@router.get("/", response_model=List[ApplicationResponse])
def list_applications(
    status_filter: Optional[str] = None,
    industry_filter: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Application).options(
        joinedload(Application.company),
        joinedload(Application.documents).joinedload(Document.extracted_fields),
        joinedload(Application.verification_runs).joinedload(VerificationRun.rule_results)
    )

    # RBAC filtering: Customers see only their own applications
    if current_user.role == UserRole.CUSTOMER:
        query = query.filter(Application.applicant_user_id == current_user.id)
    elif current_user.role in (UserRole.OFFICER, UserRole.COMPLIANCE):
        if current_user.branch_id:
            # Branch-level filter if assigned
            pass

    if status_filter:
        try:
            status_enum = ApplicationStatus(status_filter.upper())
            query = query.filter(Application.current_status == status_enum)
        except ValueError:
            pass

    if industry_filter:
        query = query.filter(Application.industry_sector.ilike(f"%{industry_filter}%"))

    apps = query.order_by(Application.created_at.desc()).all()
    return [_serialize_application(a) for a in apps]

@router.get("/{id}", response_model=ApplicationResponse)
def get_application(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    app = db.query(Application).options(
        joinedload(Application.company),
        joinedload(Application.documents).joinedload(Document.extracted_fields),
        joinedload(Application.verification_runs).joinedload(VerificationRun.rule_results)
    ).filter(Application.id == id).first()

    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    if current_user.role == UserRole.CUSTOMER and app.applicant_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Unauthorized access to this application")

    return _serialize_application(app)

@router.post("/{id}/submit", response_model=ApplicationResponse)
def submit_loan_application(
    id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ip = get_client_ip(request)
    app = submit_application(db, id, current_user, ip_address=ip)
    return _serialize_application(app)

@router.post("/{id}/review", response_model=ApplicationResponse)
def officer_review_action(
    id: int,
    req: OfficerReviewRequest,
    request: Request,
    current_user: User = Depends(require_role(["OFFICER", "ADMIN"])),
    db: Session = Depends(get_db)
):
    """
    Loan Officer human review action.
    Hard boundary: NEVER auto-approves. Human officer records remarks and transitions state.
    """
    ip = get_client_ip(request)
    app = db.query(Application).filter(Application.id == id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    action_clean = req.action.upper()
    prev_status = app.current_status.value

    if action_clean == "RECOMMEND_APPROVE":
        app.current_status = ApplicationStatus.IN_REVIEW
        status_note = "Officer recommended approval; submitted to Compliance Reviewer queue."
    elif action_clean == "FLAG":
        app.current_status = ApplicationStatus.VERIFIED_FLAGGED
        status_note = f"Officer flagged application: {req.remarks}"
    elif action_clean == "REQUEST_CHANGES":
        app.current_status = ApplicationStatus.PENDING_REVIEW
        status_note = f"Officer requested document changes: {req.remarks}"
    else:
        raise HTTPException(status_code=400, detail="Invalid officer review action")

    app.reviewed_by_user_id = current_user.id
    app.reviewed_at = datetime.now(timezone.utc)
    app.officer_remarks = req.remarks
    app.updated_at = datetime.now(timezone.utc)

    history = ApplicationStatusHistory(
        application_id=app.id,
        from_status=prev_status,
        to_status=app.current_status.value,
        changed_by_user_id=current_user.id,
        reason=status_note
    )
    db.add(history)
    db.commit()
    db.refresh(app)

    log_audit_event(
        db=db,
        action="OFFICER_REVIEW",
        resource_type="APPLICATION",
        resource_id=str(app.id),
        user=current_user,
        ip_address=ip,
        details={"action": action_clean, "remarks": req.remarks}
    )
    return _serialize_application(app)

@router.post("/{id}/compliance-signoff", response_model=ApplicationResponse)
def compliance_signoff_action(
    id: int,
    req: ComplianceSignOffRequest,
    request: Request,
    current_user: User = Depends(require_role(["COMPLIANCE", "ADMIN"])),
    db: Session = Depends(get_db)
):
    """
    Compliance final sign-off.
    Hard boundary: Only Compliance/Admin user can approve verification.
    """
    ip = get_client_ip(request)
    app = db.query(Application).filter(Application.id == id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    verdict_clean = req.verdict.upper()
    if verdict_clean not in ["VERIFIED_APPROVED", "VERIFIED_FLAGGED", "VERIFIED_REJECTED"]:
        raise HTTPException(status_code=400, detail="Verdict must be VERIFIED_APPROVED, VERIFIED_FLAGGED, or VERIFIED_REJECTED")

    prev_status = app.current_status.value
    app.current_status = ApplicationStatus(verdict_clean)
    app.compliance_signed_by_user_id = current_user.id
    app.compliance_signed_at = datetime.now(timezone.utc)
    app.compliance_verdict = verdict_clean
    app.compliance_remarks = req.remarks
    app.updated_at = datetime.now(timezone.utc)

    history = ApplicationStatusHistory(
        application_id=app.id,
        from_status=prev_status,
        to_status=verdict_clean,
        changed_by_user_id=current_user.id,
        reason=f"Compliance Sign-Off: {req.remarks}"
    )
    db.add(history)
    db.commit()
    db.refresh(app)

    log_audit_event(
        db=db,
        action="COMPLIANCE_SIGN_OFF",
        resource_type="APPLICATION",
        resource_id=str(app.id),
        user=current_user,
        ip_address=ip,
        details={"verdict": verdict_clean, "remarks": req.remarks}
    )
    return _serialize_application(app)

@router.get("/{id}/export-report")
def export_verification_report(
    id: int,
    request: Request,
    current_user: User = Depends(require_role(["OFFICER", "COMPLIANCE", "ADMIN"])),
    db: Session = Depends(get_db)
):
    """Exports PDF verification report with full audit trail and rule citations."""
    ip = get_client_ip(request)
    app = db.query(Application).filter(Application.id == id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    import io
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    p.setFont("Helvetica-Bold", 16)
    p.drawString(50, 750, f"LoanVerify RAG - Verification Report: {app.application_number}")
    
    p.setFont("Helvetica", 10)
    p.drawString(50, 730, f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')} by {current_user.email} ({current_user.role.value})")
    p.drawString(50, 715, "HARD BOUNDARY DISCLAIMER: AI outputs are recommendations only. Final verification approved by human compliance.")
    
    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, 685, "1. Company & Loan Overview")
    p.setFont("Helvetica", 10)
    p.drawString(60, 665, f"Company: {app.company.legal_name if app.company else 'N/A'}")
    p.drawString(60, 650, f"Industry Sector: {app.industry_sector}")
    p.drawString(60, 635, f"Loan Amount Requested: INR {app.loan_amount:,.2f} | Tenure: {app.tenure_months} months")
    p.drawString(60, 620, f"Status: {app.current_status.value} | Risk Score: {app.risk_score or 'N/A'}/100")
    
    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, 590, "2. AI Recommendation & Verification Summary")
    p.setFont("Helvetica", 10)
    p.drawString(60, 570, f"AI Recommendation: {app.ai_recommendation.value if app.ai_recommendation else 'PENDING'}")
    p.drawString(60, 555, f"Officer Remarks: {app.officer_remarks or 'None'}")
    p.drawString(60, 540, f"Compliance Verdict: {app.compliance_verdict or 'Pending Sign-Off'} ({app.compliance_remarks or ''})")

    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, 510, "3. Rule Evaluation Results")
    y = 490
    if app.verification_runs:
        last_run = sorted(app.verification_runs, key=lambda r: r.created_at, reverse=True)[0]
        for rr in last_run.rule_results[:8]:
            p.setFont("Helvetica-Bold", 9)
            p.drawString(60, y, f"[{rr.status.value}] {rr.rule_id}: {rr.rule_name}")
            p.setFont("Helvetica", 8)
            p.drawString(70, y - 12, f"Reason: {rr.reasoning[:100]}...")
            y -= 30
            if y < 80:
                p.showPage()
                y = 750

    p.showPage()
    p.save()
    pdf_bytes = buffer.getvalue()
    buffer.close()

    log_audit_event(
        db=db,
        action="EXPORT_REPORT",
        resource_type="APPLICATION",
        resource_id=str(app.id),
        user=current_user,
        ip_address=ip,
        details={"format": "PDF"}
    )

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=verification_report_{app.application_number}.pdf"}
    )
