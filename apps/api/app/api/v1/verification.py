from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role, get_client_ip
from app.models.all_models import Application, VerificationRun, RuleResult, User, UserRole
from app.schemas.schemas import VerificationRunResponse, RuleResultResponse
from app.rag.verifier import run_application_verification
from app.services.audit_service import log_audit_event

router = APIRouter(prefix="/verification", tags=["Verification Engine"])

def _serialize_verification_run(run: VerificationRun) -> VerificationRunResponse:
    return VerificationRunResponse(
        id=run.id,
        application_id=run.application_id,
        run_type=run.run_type,
        overall_recommendation=run.overall_recommendation.value if hasattr(run.overall_recommendation, 'value') else str(run.overall_recommendation),
        rules_passed_count=run.rules_passed_count,
        rules_failed_count=run.rules_failed_count,
        rules_review_count=run.rules_review_count,
        latency_ms=run.latency_ms,
        guardrail_status=run.guardrail_status,
        created_at=run.created_at,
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
            ) for rr in run.rule_results
        ]
    )

@router.post("/{application_id}/run", response_model=VerificationRunResponse)
def trigger_verification(
    application_id: int,
    request: Request,
    current_user: User = Depends(require_role(["OFFICER", "COMPLIANCE", "ADMIN"])),
    db: Session = Depends(get_db)
):
    ip = get_client_ip(request)
    app = db.query(Application).filter(Application.id == application_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    run = run_application_verification(db, application_id)

    log_audit_event(
        db=db,
        action="TRIGGER_VERIFICATION",
        resource_type="APPLICATION",
        resource_id=str(application_id),
        user=current_user,
        ip_address=ip,
        details={"run_id": run.id, "recommendation": run.overall_recommendation.value}
    )

    return _serialize_verification_run(run)

@router.get("/{application_id}/latest", response_model=Optional[VerificationRunResponse])
def get_latest_verification(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    run = db.query(VerificationRun).filter(
        VerificationRun.application_id == application_id
    ).order_by(VerificationRun.created_at.desc()).first()

    if not run:
        return None
    return _serialize_verification_run(run)

@router.get("/rules/definitions")
def list_rule_definitions():
    """Returns rule catalogue for admin & compliance visibility."""
    return [
        {
            "rule_id": "DET-CIBIL-001",
            "name": "Minimum Commercial Credit Bureau Score",
            "category": "COMPANY_NORM",
            "type": "DETERMINISTIC",
            "threshold": "Score >= 700 (Pass), 650-699 (Review), <650 (Fail)"
        },
        {
            "rule_id": "DET-VINTAGE-002",
            "name": "Minimum Business Operating Track Record",
            "category": "INDUSTRY_RULE",
            "type": "DETERMINISTIC",
            "threshold": "Operational age >= 3 years from incorporation"
        },
        {
            "rule_id": "DET-GST-003",
            "name": "GSTIN Checksum & Registration Integrity",
            "category": "BANK_CONDITION",
            "type": "DETERMINISTIC",
            "threshold": "15-digit compliant GSTIN format with valid state code and 'Z' position"
        },
        {
            "rule_id": "DET-TAMPER-004",
            "name": "Document Authenticity & Tamper Heuristics",
            "category": "SRS",
            "type": "DETERMINISTIC",
            "threshold": "No graphic editor software signature in PDF metadata; dates synchronized"
        },
        {
            "rule_id": "IND-SECTOR-002",
            "name": "Sector Capital Adequacy & DSCR Compliance",
            "category": "INDUSTRY_RULE",
            "type": "LLM_RAG",
            "threshold": "RAG-evaluated DSCR >= 1.25 against industry policy chunk"
        }
    ]
