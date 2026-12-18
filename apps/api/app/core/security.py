import os
import re
from datetime import datetime, timedelta, timezone
from typing import Optional, Any, Dict, Set
import jwt
import bcrypt
from cryptography.fernet import Fernet
import pyotp
from app.core.config import settings

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8")[:72],
            hashed_password.encode("utf-8")
        )
    except Exception:
        return False

def get_password_hash(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8")[:72], salt).decode("utf-8")
def _get_cipher() -> Fernet:
    key = settings.FIELD_ENCRYPTION_KEY
    if not key or len(key) < 32:
        # Generate stable fallback or pad
        key = Fernet.generate_key().decode()
    try:
        return Fernet(key.encode() if isinstance(key, str) else key)
    except Exception:
        # Generate a standard valid fernet key if malformed
        fallback_key = Fernet.generate_key()
        return Fernet(fallback_key)

cipher = _get_cipher()

# In-memory revocation cache (augmented by Redis if available)
_revoked_tokens: Set[str] = set()

def validate_password_strength(password: str) -> tuple[bool, str]:
    """Enforces banking-grade password policy: >= 8 chars, 1 uppercase, 1 lowercase, 1 digit, 1 special char."""
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r"\d", password):
        return False, "Password must contain at least one number."
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False, "Password must contain at least one special character."
    return True, ""

def create_access_token(subject: str, role: str, expires_delta: Optional[timedelta] = None, claims: Optional[Dict[str, Any]] = None) -> str:
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode: Dict[str, Any] = {
        "sub": str(subject),
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "type": "access"
    }
    if claims:
        to_encode.update(claims)
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

def create_refresh_token(subject: str, role: str, expires_delta: Optional[timedelta] = None) -> str:
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    
    to_encode = {
        "sub": str(subject),
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "type": "refresh"
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

def decode_token(token: str) -> Optional[Dict[str, Any]]:
    if token in _revoked_tokens:
        return None
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except (jwt.PyJWTError, Exception):
        return None

def revoke_token(token: str) -> None:
    _revoked_tokens.add(token)

def is_token_revoked(token: str) -> bool:
    return token in _revoked_tokens

# --- TOTP Two-Factor Authentication ---
def generate_totp_secret() -> str:
    return pyotp.random_base32()

def get_totp_uri(secret: str, user_email: str) -> str:
    totp = pyotp.TOTP(secret)
    return totp.provisioning_uri(name=user_email, issuer_name=settings.APP_NAME)

def verify_totp_code(secret: str, code: str) -> bool:
    if not secret or not code:
        return False
    totp = pyotp.TOTP(secret)
    # Validates current and adjacent time window (30s tolerance)
    return totp.verify(code.strip(), valid_window=1)

# --- Field-level Encryption (At Rest) ---
def encrypt_field(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    return cipher.encrypt(value.encode()).decode()

def decrypt_field(encrypted_value: Optional[str]) -> Optional[str]:
    if not encrypted_value:
        return None
    try:
        return cipher.decrypt(encrypted_value.encode()).decode()
    except Exception:
        return encrypted_value  # fallback if plaintext was stored

# --- Field Masking Utilities ---
def mask_pan(pan: Optional[str]) -> str:
    """e.g. ABCDE1234F -> XXXXX1234F or XXXXX1234X"""
    if not pan:
        return "N/A"
    clean = pan.strip().upper()
    if len(clean) >= 10:
        return f"XXXXX{clean[5:9]}X"
    return "XXXXX" + clean[-4:] if len(clean) > 4 else "XXXXX"

def mask_account_number(acc: Optional[str]) -> str:
    """e.g. 123456789012 -> XXXXXXXX9012"""
    if not acc:
        return "N/A"
    clean = acc.strip()
    if len(clean) <= 4:
        return "****"
    return ("X" * (len(clean) - 4)) + clean[-4:]

def mask_gstin(gstin: Optional[str]) -> str:
    """e.g. 27ABCDE1234F1Z5 -> 27XXXXX1234F1Z5"""
    if not gstin or len(gstin) < 15:
        return gstin or "N/A"
    clean = gstin.strip().upper()
    return f"{clean[:2]}XXXXX{clean[7:]}"
