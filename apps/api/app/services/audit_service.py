import json
import re
from typing import Optional, Any, Dict
from sqlalchemy.orm import Session
from app.models.all_models import AuditLog, User

# PII Redaction patterns
PAN_REGEX = re.compile(r"[A-Z]{5}[0-9]{4}[A-Z]")
ACCOUNT_REGEX = re.compile(r"\b\d{9,18}\b")
PASSWORD_REGEX = re.compile(r'("password"|"hashed_password"|"secret"):\s*"[^"]+"')

def redact_pii(text: str) -> str:
    """Sanitizes sensitive financial and auth data from audit logs."""
    if not text:
        return text
    # Redact PAN
    redacted = PAN_REGEX.sub("XXXXX1234X", text)
    # Redact Account Numbers
    redacted = ACCOUNT_REGEX.sub("XXXXXXXX1234", redacted)
    # Redact passwords
    redacted = PASSWORD_REGEX.sub(r'\1: "[REDACTED]"', redacted)
    return redacted

def log_audit_event(
    db: Session,
    action: str,
    resource_type: str,
    resource_id: str,
    user: Optional[User] = None,
    user_email: Optional[str] = None,
    user_role: Optional[str] = None,
    ip_address: str = "127.0.0.1",
    user_agent: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None
) -> AuditLog:
    """Writes an immutable audit log entry."""
    email = user.email if user else (user_email or "SYSTEM")
    role = user.role.value if user and hasattr(user.role, 'value') else (user_role or "SYSTEM")
    user_id = user.id if user else None

    details_str = None
    if details:
        raw_json = json.dumps(details)
        details_str = redact_pii(raw_json)

    audit_entry = AuditLog(
        user_id=user_id,
        user_email=email,
        role=str(role),
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        ip_address=ip_address or "127.0.0.1",
        user_agent=user_agent,
        details_json=details_str
    )
    db.add(audit_entry)
    db.commit()
    db.refresh(audit_entry)
    return audit_entry
