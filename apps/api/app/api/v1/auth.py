from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    get_password_hash, create_access_token, create_refresh_token,
    decode_token, revoke_token, validate_password_strength,
    generate_totp_secret, get_totp_uri, verify_totp_code
)
from app.core.dependencies import get_current_user, get_client_ip, security_scheme
from app.models.all_models import User, UserRole
from app.schemas.schemas import (
    UserRegisterRequest, LoginRequest, TokenResponse,
    RefreshTokenRequest, UserResponse, TwoFactorSetupResponse,
    TwoFactorVerifyRequest
)
from app.interfaces.auth_provider import get_auth_provider
from app.services.audit_service import log_audit_event

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(
    req: UserRegisterRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    ip = get_client_ip(request)
    # Check if email exists
    existing = db.query(User).filter(User.email == req.email.strip().lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email address already exists."
        )

    # Password validation
    is_valid, msg = validate_password_strength(req.password)
    if not is_valid:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)

    # Validate role
    role_str = req.role.upper() if req.role else "CUSTOMER"
    if role_str not in [r.value for r in UserRole]:
        role_str = UserRole.CUSTOMER.value

    user = User(
        email=req.email.strip().lower(),
        hashed_password=get_password_hash(req.password),
        full_name=req.full_name.strip(),
        role=UserRole(role_str),
        branch_id=req.branch_id,
        is_active=True,
        is_verified=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    log_audit_event(
        db=db,
        action="USER_REGISTRATION",
        resource_type="USER",
        resource_id=str(user.id),
        user=user,
        ip_address=ip,
        details={"email": user.email, "role": user.role.value}
    )

    return user

@router.post("/login", response_model=TokenResponse)
def login(
    req: LoginRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    ip = get_client_ip(request)
    auth_provider = get_auth_provider()

    result = auth_provider.authenticate(
        db=db,
        credentials={"email": req.email, "password": req.password, "totp_code": req.totp_code}
    )

    if not result.success:
        if result.requires_2fa:
            return TokenResponse(
                access_token="",
                refresh_token="",
                expires_in_minutes=0,
                user_id=result.user.id,
                email=result.user.email,
                full_name=result.user.full_name,
                role=result.user.role.value,
                branch_id=result.user.branch_id,
                totp_required=True,
                totp_enabled=True
            )
        
        # Log failed attempt
        log_audit_event(
            db=db,
            action="LOGIN_FAILED",
            resource_type="USER",
            resource_id=req.email,
            user_email=req.email,
            user_role="UNKNOWN",
            ip_address=ip,
            details={"reason": result.error_message, "locked": result.is_locked}
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED if not result.is_locked else status.HTTP_403_FORBIDDEN,
            detail=result.error_message
        )

    user = result.user
    role_str = user.role.value if hasattr(user.role, 'value') else str(user.role)
    access_token = create_access_token(subject=str(user.id), role=role_str)
    refresh_token = create_refresh_token(subject=str(user.id), role=role_str)

    log_audit_event(
        db=db,
        action="LOGIN_SUCCESS",
        resource_type="USER",
        resource_id=str(user.id),
        user=user,
        ip_address=ip,
        details={"email": user.email, "role": role_str}
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=role_str,
        branch_id=user.branch_id,
        totp_required=False,
        totp_enabled=user.totp_enabled
    )

@router.post("/refresh", response_model=TokenResponse)
def refresh_token(
    req: RefreshTokenRequest,
    db: Session = Depends(get_db)
):
    payload = decode_token(req.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )
    
    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or deactivated"
        )

    # Invalidate previous refresh token and issue fresh pair
    revoke_token(req.refresh_token)
    role_str = user.role.value if hasattr(user.role, 'value') else str(user.role)
    new_access = create_access_token(subject=str(user.id), role=role_str)
    new_refresh = create_refresh_token(subject=str(user.id), role=role_str)

    return TokenResponse(
        access_token=new_access,
        refresh_token=new_refresh,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=role_str,
        branch_id=user.branch_id,
        totp_required=False,
        totp_enabled=user.totp_enabled
    )

@router.post("/logout")
def logout(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ip = get_client_ip(request)
    if credentials:
        revoke_token(credentials.credentials)

    log_audit_event(
        db=db,
        action="LOGOUT",
        resource_type="USER",
        resource_id=str(current_user.id),
        user=current_user,
        ip_address=ip
    )
    return {"message": "Successfully logged out. Session terminated."}

@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user

@router.post("/setup-2fa", response_model=TwoFactorSetupResponse)
def setup_2fa(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    secret = generate_totp_secret()
    current_user.totp_secret = secret
    db.commit()

    otpauth_url = get_totp_uri(secret, current_user.email)
    return TwoFactorSetupResponse(
        secret=secret,
        otpauth_url=otpauth_url
    )

@router.post("/verify-2fa")
def verify_2fa(
    req: TwoFactorVerifyRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ip = get_client_ip(request)
    if not current_user.totp_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA setup not initiated. Call /setup-2fa first."
        )

    if not verify_totp_code(current_user.totp_secret, req.code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid 6-digit TOTP code."
        )

    current_user.totp_enabled = True
    db.commit()

    log_audit_event(
        db=db,
        action="2FA_ENABLED",
        resource_type="USER",
        resource_id=str(current_user.id),
        user=current_user,
        ip_address=ip
    )
    return {"message": "Two-factor authentication successfully verified and enabled."}

@router.post("/disable-2fa")
def disable_2fa(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ip = get_client_ip(request)
    current_user.totp_enabled = False
    current_user.totp_secret = None
    db.commit()

    log_audit_event(
        db=db,
        action="2FA_DISABLED",
        resource_type="USER",
        resource_id=str(current_user.id),
        user=current_user,
        ip_address=ip
    )
    return {"message": "Two-factor authentication disabled."}
