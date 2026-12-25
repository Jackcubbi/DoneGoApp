from datetime import timedelta
import hashlib

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.admin import AuditLog, PasswordReset
from app.models.user import User
from app.services import app_settings, audit
from app.services.accounts import build_export, delete_user, export_filename, utcnow
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, PasswordResetRequest
from app.schemas.user import (
    UserOut, UserUpdate, PasswordChange, EmailChange, AccountDelete, RoleChange,
)
from app.services.auth import hash_password, verify_password, create_access_token
from app.dependencies import get_current_user
from app.services.notify import notify_open_invites
from app.models.firm import Organization
from app.routers.firms import request_join
from app.services.access import FIRM_ROLES, JOINER_ROLES
from app.services.firm_sync import ensure_firm

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if not app_settings.get(db, "registration_open"):
        raise HTTPException(status_code=403, detail="Registration closed")
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(
        name=payload.name,
        surname=payload.surname,
        email=payload.email,
        phone=payload.phone,
        role=payload.role,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.flush()  # assigns user.id
    # No starter work codes: each user creates their own for extra work (lisätyöt)
    notify_open_invites(db, user)
    if payload.join_org_id and user.role in JOINER_ROLES:
        org = db.get(Organization, payload.join_org_id)
        if org and org.join_open:  # a firm that closed joining meanwhile is skipped: sign-up still succeeds
            try:
                request_join(db, user, org)
            except HTTPException:
                pass  # firm full: the person can ask again from Settings
    db.commit()
    db.refresh(user)
    return user


# Sign-in throttling: this many failures for one email within the window
MAX_FAILED_LOGINS = 5
FAILED_LOGIN_WINDOW = timedelta(minutes=15)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email = payload.email.lower()
    since = utcnow() - FAILED_LOGIN_WINDOW
    failures = (
        db.query(func.count(AuditLog.id))
        .filter(AuditLog.action == "login_failed", AuditLog.email == email, AuditLog.at >= since)
        .scalar()
    )
    if failures >= MAX_FAILED_LOGINS:
        audit.log(db, "login_throttled", email=email, request=request)
        db.commit()
        raise HTTPException(status_code=429, detail="Too many attempts")

    user = db.query(User).filter(func.lower(User.email) == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        audit.log(db, "login_failed", email=email,
                  target_user_id=user.id if user else None, request=request)
        db.commit()
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if user.is_blocked:
        raise HTTPException(status_code=403, detail="Account blocked")
    user.last_login_at = utcnow()
    db.commit()
    return TokenResponse(access_token=create_access_token(user.id))


@router.get("/app-config")
def app_config(db: Session = Depends(get_db)):
    """Public settings the app needs before or right after sign-in."""
    data = app_settings.get_all(db)
    return {"registration_open": data["registration_open"], "announcement": data["announcement"],
            "time_tracking_enabled": data["time_tracking_enabled"]}


@router.post("/password-reset", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(payload: PasswordResetRequest, request: Request, db: Session = Depends(get_db)):
    """Use a single-use reset link created by an admin."""
    token_hash = hashlib.sha256(payload.token.encode()).hexdigest()
    reset = db.query(PasswordReset).filter(PasswordReset.token_hash == token_hash).first()
    if reset is None or reset.used_at is not None or reset.expires_at < utcnow():
        raise HTTPException(status_code=400, detail="Invalid or expired link")
    user = db.get(User, reset.user_id)
    if user is None:
        raise HTTPException(status_code=400, detail="Invalid or expired link")
    user.password_hash = hash_password(payload.new_password)
    reset.used_at = utcnow()
    audit.log(db, "password_reset_used", actor_id=user.id, target_user_id=user.id, request=request)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UserOut)
def update_me(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    changes = payload.model_dump(exclude_unset=True)
    if current_user.role and changes.get("role", current_user.role) != current_user.role:
        # The first role is picked freely; changing it later goes through POST /me/role
        raise HTTPException(status_code=400, detail="Password required to change role")
    for field, value in changes.items():
        if field == "discoverable" and value is None:
            continue  # NOT NULL column
        setattr(current_user, field, value)
    ensure_firm(db, current_user)  # Yritys/Toiminimi: the firm follows the company details
    db.commit()
    db.refresh(current_user)
    return current_user


def _check_password(user: User, password: str) -> None:
    if not verify_password(password, user.password_hash):
        raise HTTPException(status_code=400, detail="Invalid password")


@router.post("/me/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    payload: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _check_password(current_user, payload.current_password)
    current_user.password_hash = hash_password(payload.new_password)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/me/role", response_model=UserOut)
def change_role(
    payload: RoleChange,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Change the account role. A firm the user owns stays theirs whatever the new role."""
    _check_password(current_user, payload.password)
    old = current_user.role
    if payload.role != old:
        to_firm = payload.role in FIRM_ROLES
        if to_firm and not payload.accept_liability:
            # Yritys/Toiminimi: the user confirms acting with a business's responsibility
            raise HTTPException(status_code=400, detail="Liability must be accepted")
        current_user.role = payload.role
        ensure_firm(db, current_user)  # Yritys/Toiminimi with a company name: the firm is made now
        details = {"from": old, "to": payload.role}
        if to_firm:
            details["liability_accepted"] = True
        audit.log(db, "role_changed", actor_id=current_user.id, target_user_id=current_user.id,
                  details=details, request=request)
        db.commit()
        db.refresh(current_user)
    return current_user


@router.post("/me/email", response_model=UserOut)
def change_email(
    payload: EmailChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _check_password(current_user, payload.password)
    taken = (
        db.query(User)
        .filter(User.email == payload.new_email, User.id != current_user.id)
        .first()
    )
    if taken:
        raise HTTPException(status_code=400, detail="Email already registered")
    current_user.email = payload.new_email
    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/me/export")
def export_my_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Everything stored about the user, as a JSON download (GDPR art. 15/20)."""
    return JSONResponse(
        content=build_export(db, current_user),
        headers={"Content-Disposition": f'attachment; filename="{export_filename()}"'},
    )


@router.post("/me/delete", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    payload: AccountDelete,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Permanently delete the account and everything that belongs to it."""
    _check_password(current_user, payload.password)
    delete_user(db, current_user)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
