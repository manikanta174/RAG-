from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.models.all_models import User
from app.core.security import verify_password, get_password_hash, verify_totp_code

class AuthResult:
    def __init__(
        self,
        success: bool,
        user: Optional[User] = None,
        error_message: Optional[str] = None,
        requires_2fa: bool = False,
        is_locked: bool = False
    ):
        self.success = success
        self.user = user
        self.error_message = error_message
        self.requires_2fa = requires_2fa
        self.is_locked = is_locked

class AuthProvider(ABC):
    @abstractmethod
    def authenticate(self, db: Session, credentials: Dict[str, Any]) -> AuthResult:
        """Authenticate user credentials."""
        pass

    @abstractmethod
    def verify_two_factor(self, user: User, code: str) -> bool:
        """Verify 2FA code."""
        pass

class LocalAuthProvider(AuthProvider):
    def authenticate(self, db: Session, credentials: Dict[str, Any]) -> AuthResult:
        email = credentials.get("email", "").strip().lower()
        password = credentials.get("password", "")
        totp_code = credentials.get("totp_code")

        user = db.query(User).filter(User.email == email).first()
        if not user:
            return AuthResult(success=False, error_message="Invalid credentials")

        # Check account lock status
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        if user.locked_until:
            lock_until = user.locked_until
            if lock_until.tzinfo is None:
                lock_until = lock_until.replace(tzinfo=timezone.utc)
            if now < lock_until:
                remaining_mins = int((lock_until - now).total_seconds() / 60) + 1
                return AuthResult(
                    success=False,
                    is_locked=True,
                    error_message=f"Account is locked due to repeated failed attempts. Try again in {remaining_mins} minutes."
                )
            else:
                # Unlock after lockout period expired
                user.locked_until = None
                user.failed_login_attempts = 0
                db.commit()

        if not verify_password(password, user.hashed_password):
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= 5:
                from datetime import timedelta
                user.locked_until = now + timedelta(minutes=30)
                db.commit()
                return AuthResult(
                    success=False,
                    is_locked=True,
                    error_message="Account locked due to 5 consecutive failed login attempts. Locked for 30 minutes."
                )
            db.commit()
            return AuthResult(success=False, error_message="Invalid credentials")

        # Password verified; reset failed attempts
        user.failed_login_attempts = 0

        # Check 2FA requirement
        if user.totp_enabled:
            if not totp_code:
                return AuthResult(success=False, user=user, requires_2fa=True)
            if not verify_totp_code(user.totp_secret, totp_code):
                return AuthResult(success=False, error_message="Invalid 2FA verification code")

        user.last_login_at = now
        user.last_activity_at = now
        db.commit()
        return AuthResult(success=True, user=user)

    def verify_two_factor(self, user: User, code: str) -> bool:
        if not user.totp_secret:
            return False
        return verify_totp_code(user.totp_secret, code)

class BankOIDCAuthProvider(AuthProvider):
    """Stub adapter for Bank OIDC / SSO integration."""
    def authenticate(self, db: Session, credentials: Dict[str, Any]) -> AuthResult:
        # In production bank SSO, validates ID token / OAuth authorization code
        auth_code = credentials.get("code")
        if not auth_code:
            return AuthResult(success=False, error_message="OIDC authorization code missing")
        return AuthResult(success=False, error_message="Bank OIDC provider not configured in current environment")

    def verify_two_factor(self, user: User, code: str) -> bool:
        return True

def get_auth_provider() -> AuthProvider:
    from app.core.config import settings
    if settings.AUTH_PROVIDER == "oidc":
        return BankOIDCAuthProvider()
    return LocalAuthProvider()
