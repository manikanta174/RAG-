import enum
from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Text, Float, Boolean, DateTime,
    ForeignKey, Enum, Index
)
from sqlalchemy.orm import relationship
from app.core.database import Base

class UserRole(str, enum.Enum):
    CUSTOMER = "CUSTOMER"
    OFFICER = "OFFICER"
    COMPLIANCE = "COMPLIANCE"
    ADMIN = "ADMIN"

class ApplicationStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    IN_SCANNING = "IN_SCANNING"
    PENDING_REVIEW = "PENDING_REVIEW"
    IN_REVIEW = "IN_REVIEW"
    VERIFIED_APPROVED = "VERIFIED_APPROVED"
    VERIFIED_FLAGGED = "VERIFIED_FLAGGED"
    VERIFIED_REJECTED = "VERIFIED_REJECTED"

class AIRecommendation(str, enum.Enum):
    RECOMMEND_PASS = "RECOMMEND_PASS"
    RECOMMEND_REVIEW = "RECOMMEND_REVIEW"
    RECOMMEND_REJECT = "RECOMMEND_REJECT"

class DocumentType(str, enum.Enum):
    ITR = "ITR"
    PAN = "PAN"
    GST = "GST"
    CIBIL = "CIBIL"
    BANK_STATEMENT = "BANK_STATEMENT"

class DocumentStatus(str, enum.Enum):
    NOT_UPLOADED = "NOT_UPLOADED"
    UPLOADED = "UPLOADED"
    SCANNING = "SCANNING"
    NEEDS_MANUAL_REVIEW = "NEEDS_MANUAL_REVIEW"
    VERIFIED = "VERIFIED"
    FLAGGED = "FLAGGED"
    REJECTED = "REJECTED"

class VerificationPath(str, enum.Enum):
    MANUAL = "MANUAL"
    AUTOMATED = "AUTOMATED"

class RuleCategory(str, enum.Enum):
    COMPANY_NORM = "COMPANY_NORM"
    INDUSTRY_RULE = "INDUSTRY_RULE"
    BANK_CONDITION = "BANK_CONDITION"
    SRS = "SRS"

class RuleStatus(str, enum.Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    NEEDS_REVIEW = "NEEDS_REVIEW"

def utcnow():
    return datetime.now(timezone.utc)

# ----------------- BRANCH & USER -----------------
class Branch(Base):
    __tablename__ = "branches"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    code = Column(String(20), unique=True, index=True, nullable=False)
    city = Column(String(50), nullable=False)
    state = Column(String(50), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)

    users = relationship("User", back_populates="branch")

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(150), nullable=False)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.CUSTOMER)
    branch_id = Column(Integer, ForeignKey("branches.id"), nullable=True)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=True)
    
    # 2FA
    totp_secret = Column(String(64), nullable=True)
    totp_enabled = Column(Boolean, default=False)
    
    # Security lockout
    failed_login_attempts = Column(Integer, default=0)
    locked_until = Column(DateTime, nullable=True)
    last_login_at = Column(DateTime, nullable=True)
    last_activity_at = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    branch = relationship("Branch", back_populates="users")
    companies = relationship("Company", back_populates="owner")
    applications = relationship("Application", foreign_keys="Application.applicant_user_id", back_populates="applicant")

# ----------------- COMPANY & APPLICATION -----------------
class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    legal_name = Column(String(255), nullable=False)
    trade_name = Column(String(255), nullable=True)
    pan_encrypted = Column(String(255), nullable=False)
    gstin = Column(String(20), nullable=False, index=True)
    cin = Column(String(30), nullable=True)
    industry = Column(String(100), nullable=False)  # Manufacturing, IT Services, Textile/Pharma, etc.
    incorporation_date = Column(String(50), nullable=False)  # YYYY-MM-DD
    registered_address = Column(Text, nullable=False)
    annual_turnover = Column(Float, nullable=True)
    created_at = Column(DateTime, default=utcnow)

    owner = relationship("User", back_populates="companies")
    applications = relationship("Application", back_populates="company")
    loan_history = relationship("LoanHistoryRecord", back_populates="company")

class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True)
    application_number = Column(String(50), unique=True, index=True, nullable=False)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    applicant_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    loan_amount = Column(Float, nullable=False)
    tenure_months = Column(Integer, nullable=False)
    industry_sector = Column(String(100), nullable=False)
    purpose = Column(Text, nullable=False)
    
    current_status = Column(Enum(ApplicationStatus), default=ApplicationStatus.DRAFT, nullable=False)
    risk_score = Column(Float, nullable=True)
    
    # AI Recommendation (Mandatory hard boundary: recommendation only!)
    ai_recommendation = Column(Enum(AIRecommendation), nullable=True)
    ai_recommendation_reason = Column(Text, nullable=True)
    
    # Loan Officer human review
    reviewed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    officer_remarks = Column(Text, nullable=True)
    
    # Compliance human sign-off
    compliance_signed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    compliance_signed_at = Column(DateTime, nullable=True)
    compliance_verdict = Column(String(50), nullable=True)
    compliance_remarks = Column(Text, nullable=True)

    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    company = relationship("Company", back_populates="applications")
    applicant = relationship("User", foreign_keys=[applicant_user_id], back_populates="applications")
    documents = relationship("Document", back_populates="application", cascade="all, delete-orphan")
    verification_runs = relationship("VerificationRun", back_populates="application")
    messages = relationship("Message", back_populates="application")

class ApplicationStatusHistory(Base):
    __tablename__ = "application_status_history"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False)
    from_status = Column(String(50), nullable=False)
    to_status = Column(String(50), nullable=False)
    changed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow)

# ----------------- DOCUMENTS & EXTRACTED FIELDS -----------------
class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False)
    doc_type = Column(Enum(DocumentType), nullable=False)
    original_filename = Column(String(255), nullable=False)
    storage_key = Column(String(500), nullable=False)
    mime_type = Column(String(100), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    sha256_checksum = Column(String(64), nullable=False)
    
    verification_path = Column(Enum(VerificationPath), default=VerificationPath.AUTOMATED, nullable=False)
    status = Column(Enum(DocumentStatus), default=DocumentStatus.UPLOADED, nullable=False)
    virus_scan_status = Column(String(50), default="CLEAN")
    upload_ip = Column(String(50), nullable=True)
    
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    application = relationship("Application", back_populates="documents")
    extracted_fields = relationship("ExtractedField", back_populates="document", cascade="all, delete-orphan")

class ExtractedField(Base):
    __tablename__ = "extracted_fields"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    field_name = Column(String(100), nullable=False)  # pan_number, gstin, turnover, cibil_score, etc.
    field_value_raw = Column(Text, nullable=True)
    field_value_masked = Column(String(255), nullable=True)
    field_value_encrypted = Column(Text, nullable=True)
    confidence_score = Column(Float, default=1.0)
    page_number = Column(Integer, default=1)
    bounding_box = Column(Text, nullable=True)
    
    # Human override
    is_overridden = Column(Boolean, default=False)
    overridden_value = Column(Text, nullable=True)
    overridden_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow)

    document = relationship("Document", back_populates="extracted_fields")

# ----------------- VERIFICATION & RULES -----------------
class VerificationRun(Base):
    __tablename__ = "verification_runs"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False)
    run_type = Column(String(50), default="HYBRID")
    overall_recommendation = Column(Enum(AIRecommendation), nullable=False)
    rules_passed_count = Column(Integer, default=0)
    rules_failed_count = Column(Integer, default=0)
    rules_review_count = Column(Integer, default=0)
    latency_ms = Column(Float, default=0.0)
    guardrail_status = Column(String(50), default="SAFE")
    created_at = Column(DateTime, default=utcnow)

    application = relationship("Application", back_populates="verification_runs")
    rule_results = relationship("RuleResult", back_populates="verification_run", cascade="all, delete-orphan")

class RuleResult(Base):
    __tablename__ = "rule_results"

    id = Column(Integer, primary_key=True, index=True)
    verification_run_id = Column(Integer, ForeignKey("verification_runs.id"), nullable=False)
    rule_id = Column(String(50), nullable=False)
    rule_name = Column(String(255), nullable=False)
    rule_category = Column(Enum(RuleCategory), nullable=False)
    engine_type = Column(String(50), default="HYBRID")  # DETERMINISTIC, LLM_RAG
    status = Column(Enum(RuleStatus), nullable=False)
    
    evidence_from_document = Column(Text, nullable=True)
    cited_policy_chunk_ids = Column(Text, nullable=True)
    reasoning = Column(Text, nullable=False)
    confidence = Column(Float, default=1.0)
    
    deterministic_override = Column(Boolean, default=False)
    disagreement_flag = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)

    verification_run = relationship("VerificationRun", back_populates="rule_results")

# ----------------- KNOWLEDGE BASE -----------------
class KBSource(Base):
    __tablename__ = "kb_sources"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    category = Column(String(50), nullable=False)  # company_norm, industry_rule, bank_condition, srs
    industry = Column(String(100), default="ALL")
    version = Column(String(20), default="1.0")
    effective_date = Column(String(20), default="2026-01-01")
    filename = Column(String(255), nullable=False)
    storage_key = Column(String(500), nullable=False)
    chunk_count = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)

    chunks = relationship("KBChunk", back_populates="source", cascade="all, delete-orphan")

class KBChunk(Base):
    __tablename__ = "kb_chunks"

    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(Integer, ForeignKey("kb_sources.id"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    heading = Column(String(255), nullable=True)
    content = Column(Text, nullable=False)
    vector_id = Column(String(100), nullable=False)
    metadata_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow)

    source = relationship("KBSource", back_populates="chunks")

# ----------------- LOAN HISTORY -----------------
class LoanHistoryRecord(Base):
    __tablename__ = "loan_history_records"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    lender_name = Column(String(150), nullable=False)
    loan_type = Column(String(100), nullable=False)
    sanctioned_amount = Column(Float, nullable=False)
    current_balance = Column(Float, nullable=False)
    emi_amount = Column(Float, nullable=False)
    status = Column(String(50), default="ACTIVE")  # ACTIVE, CLOSED, DEFAULT
    dpd_status = Column(String(20), default="0")   # 0, 30+, 60+, 90+
    overdue_amount = Column(Float, default=0.0)
    opened_date = Column(String(50), nullable=False)
    closed_date = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=utcnow)

    company = relationship("Company", back_populates="loan_history")

# ----------------- MESSAGES & AUDIT LOG -----------------
class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False)
    sender_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    recipient_email = Column(String(255), nullable=False)
    subject = Column(String(255), nullable=False)
    body = Column(Text, nullable=False)
    message_type = Column(String(50), default="MAILBACK")  # MAILBACK, NOTICE, CHAT
    status = Column(String(50), default="SENT")
    sent_at = Column(DateTime, default=utcnow)
    created_at = Column(DateTime, default=utcnow)

    application = relationship("Application", back_populates="messages")

class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False)
    link = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=utcnow)

class AuditLog(Base):
    """Immutable, append-only security and compliance audit log."""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True)
    user_email = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False)
    action = Column(String(100), nullable=False, index=True)
    resource_type = Column(String(100), nullable=False)
    resource_id = Column(String(100), nullable=False)
    ip_address = Column(String(50), nullable=False)
    user_agent = Column(String(255), nullable=True)
    details_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow, index=True)
