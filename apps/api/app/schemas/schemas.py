from typing import Optional, List, Any, Dict
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field

# --- AUTH SCHEMAS ---
class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: Optional[str] = "CUSTOMER"
    branch_id: Optional[int] = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    totp_code: Optional[str] = None

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user_id: int
    email: str
    full_name: str
    role: str
    branch_id: Optional[int] = None
    totp_required: bool = False
    totp_enabled: bool = False

class TwoFactorSetupResponse(BaseModel):
    secret: str
    otpauth_url: str
    qr_svg: Optional[str] = None

class TwoFactorVerifyRequest(BaseModel):
    code: str

class RefreshTokenRequest(BaseModel):
    refresh_token: str

class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    branch_id: Optional[int] = None
    is_active: bool
    is_verified: bool
    totp_enabled: bool
    last_login_at: Optional[datetime] = None

    class Config:
        from_attributes = True

# --- COMPANY SCHEMAS ---
class CompanyCreate(BaseModel):
    legal_name: str
    trade_name: Optional[str] = None
    pan: str
    gstin: str
    cin: Optional[str] = None
    industry: str
    incorporation_date: str
    registered_address: str
    annual_turnover: Optional[float] = None

class CompanyResponse(BaseModel):
    id: int
    user_id: int
    legal_name: str
    trade_name: Optional[str] = None
    pan_masked: str
    gstin_masked: str
    cin: Optional[str] = None
    industry: str
    incorporation_date: str
    registered_address: str
    annual_turnover: Optional[float] = None

    class Config:
        from_attributes = True

# --- APPLICATION SCHEMAS ---
class ApplicationCreate(BaseModel):
    company: CompanyCreate
    loan_amount: float
    tenure_months: int
    industry_sector: str
    purpose: str

class ExtractedFieldResponse(BaseModel):
    id: int
    field_name: str
    field_value_masked: Optional[str] = None
    confidence_score: float
    page_number: int
    is_overridden: bool
    overridden_value: Optional[str] = None

    class Config:
        from_attributes = True

class DocumentResponse(BaseModel):
    id: int
    application_id: int
    doc_type: str
    original_filename: str
    file_size_bytes: int
    sha256_checksum: str
    verification_path: str
    status: str
    virus_scan_status: str
    created_at: datetime
    extracted_fields: List[ExtractedFieldResponse] = []

    class Config:
        from_attributes = True

class RuleResultResponse(BaseModel):
    id: int
    rule_id: str
    rule_name: str
    rule_category: str
    engine_type: str
    status: str
    evidence_from_document: Optional[str] = None
    cited_policy_chunk_ids: Optional[str] = None
    reasoning: str
    confidence: float
    deterministic_override: bool
    disagreement_flag: bool

    class Config:
        from_attributes = True

class VerificationRunResponse(BaseModel):
    id: int
    application_id: int
    run_type: str
    overall_recommendation: str
    rules_passed_count: int
    rules_failed_count: int
    rules_review_count: int
    latency_ms: float
    guardrail_status: str
    created_at: datetime
    rule_results: List[RuleResultResponse] = []

    class Config:
        from_attributes = True

class ApplicationResponse(BaseModel):
    id: int
    application_number: str
    company_id: int
    applicant_user_id: int
    loan_amount: float
    tenure_months: int
    industry_sector: str
    purpose: str
    current_status: str
    risk_score: Optional[float] = None
    ai_recommendation: Optional[str] = None
    ai_recommendation_reason: Optional[str] = None
    reviewed_by_user_id: Optional[int] = None
    reviewed_at: Optional[datetime] = None
    officer_remarks: Optional[str] = None
    compliance_signed_by_user_id: Optional[int] = None
    compliance_signed_at: Optional[datetime] = None
    compliance_verdict: Optional[str] = None
    compliance_remarks: Optional[str] = None
    created_at: datetime
    company: Optional[CompanyResponse] = None
    documents: List[DocumentResponse] = []
    latest_verification_run: Optional[VerificationRunResponse] = None

    class Config:
        from_attributes = True

# --- AUDIT, REVIEW & COMPLIANCE ACTIONS ---
class OfficerReviewRequest(BaseModel):
    action: str = Field(..., description="'RECOMMEND_APPROVE', 'FLAG', 'REQUEST_CHANGES'")
    remarks: str

class ComplianceSignOffRequest(BaseModel):
    verdict: str = Field(..., description="'VERIFIED_APPROVED', 'VERIFIED_FLAGGED', 'VERIFIED_REJECTED'")
    remarks: str

class FieldOverrideRequest(BaseModel):
    overridden_value: str
    reason: str

class AuditLogResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    user_email: str
    role: str
    action: str
    resource_type: str
    resource_id: str
    ip_address: str
    user_agent: Optional[str] = None
    details_json: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

# --- KNOWLEDGE BASE ---
class KBSourceResponse(BaseModel):
    id: int
    title: str
    category: str
    industry: str
    version: str
    effective_date: str
    filename: str
    chunk_count: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

# --- LOAN HISTORY ---
class LoanHistoryResponse(BaseModel):
    id: int
    lender_name: str
    loan_type: str
    sanctioned_amount: float
    current_balance: float
    emi_amount: float
    status: str
    dpd_status: str
    overdue_amount: float
    opened_date: str
    closed_date: Optional[str] = None

    class Config:
        from_attributes = True

class LoanRiskSummary(BaseModel):
    total_active_loans: int
    total_sanctioned_amount: float
    total_current_balance: float
    total_monthly_emi: float
    max_dpd_status: str
    overdue_flag: bool
    estimated_dscr: float
    risk_tier: str  # LOW, MODERATE, HIGH

# --- ASSISTANT & MAILBACK ---
class MailbackCreateRequest(BaseModel):
    recipient_email: EmailStr
    subject: str
    body: str

class MailbackResponse(BaseModel):
    id: int
    application_id: int
    recipient_email: str
    subject: str
    body: str
    status: str
    sent_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class ChatRequest(BaseModel):
    question: str

class ChatCitation(BaseModel):
    title: str
    category: str
    excerpt: str

class ChatResponse(BaseModel):
    answer: str
    citations: List[ChatCitation] = []
    disclaimer: str = "AI recommendation - requires human approval"

class AudioBriefingResponse(BaseModel):
    title: str
    duration_estimate_seconds: int
    script: str
    disclaimer: str = "Informational AI-generated executive briefing - not an approval decision"
