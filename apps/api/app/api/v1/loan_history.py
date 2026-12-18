from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.all_models import Company, LoanHistoryRecord, User, UserRole
from app.schemas.schemas import LoanHistoryResponse, LoanRiskSummary
from app.interfaces.credit_bureau import get_credit_bureau_client
from app.core.security import decrypt_field

router = APIRouter(prefix="/loan-history", tags=["Previous Loan History"])

@router.get("/company/{company_id}", response_model=Dict[str, Any])
def get_company_loan_history(
    company_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    if current_user.role == UserRole.CUSTOMER and company.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Unauthorized access to this company's loan history")

    records = db.query(LoanHistoryRecord).filter(
        LoanHistoryRecord.company_id == company_id
    ).order_by(LoanHistoryRecord.created_at.desc()).all()

    # If no records stored in DB yet, fetch from credit bureau client & seed DB
    if not records:
        bureau = get_credit_bureau_client()
        pan_raw = decrypt_field(company.pan_encrypted) or "AAACR1234F"
        report = bureau.fetch_commercial_report(pan=pan_raw, gstin=company.gstin)
        for fac in report.get("facilities", []):
            rec = LoanHistoryRecord(
                company_id=company.id,
                lender_name=fac["lender_name"],
                loan_type=fac["loan_type"],
                sanctioned_amount=fac["sanctioned_amount"],
                current_balance=fac["current_balance"],
                emi_amount=fac["emi_amount"],
                status=fac["status"],
                dpd_status=fac["dpd_status"],
                overdue_amount=fac["overdue_amount"],
                opened_date=fac["opened_date"],
                closed_date=fac.get("closed_date")
            )
            db.add(rec)
        db.commit()
        records = db.query(LoanHistoryRecord).filter(
            LoanHistoryRecord.company_id == company_id
        ).all()

    # Calculate summary metrics
    active_recs = [r for r in records if r.status == "ACTIVE"]
    tot_sanctioned = sum(r.sanctioned_amount for r in records)
    tot_balance = sum(r.current_balance for r in active_recs)
    tot_emi = sum(r.emi_amount for r in active_recs)
    has_overdue = any(r.overdue_amount > 0 or r.dpd_status not in ("0", "CURRENT") for r in records)

    summary = LoanRiskSummary(
        total_active_loans=len(active_recs),
        total_sanctioned_amount=tot_sanctioned,
        total_current_balance=tot_balance,
        total_monthly_emi=tot_emi,
        max_dpd_status="0" if not has_overdue else "30+",
        overdue_flag=has_overdue,
        estimated_dscr=1.85,
        risk_tier="LOW" if not has_overdue else "MODERATE"
    )

    return {
        "company_id": company.id,
        "company_name": company.legal_name,
        "summary": summary.model_dump(),
        "facilities": [
            LoanHistoryResponse(
                id=r.id,
                lender_name=r.lender_name,
                loan_type=r.loan_type,
                sanctioned_amount=r.sanctioned_amount,
                current_balance=r.current_balance,
                emi_amount=r.emi_amount,
                status=r.status,
                dpd_status=r.dpd_status,
                overdue_amount=r.overdue_amount,
                opened_date=r.opened_date,
                closed_date=r.closed_date
            ) for r in records
        ]
    }
