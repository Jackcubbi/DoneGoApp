from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.avatar import Avatar
from app.models.project import Project
from app.models.weekly_report import WeeklyReport
from app.models.work_code import WorkCode
from app.models.work_entry import WorkEntry
from app.schemas.project import ProjectOut
from app.schemas.report import ReportOut
from app.schemas.work_code import WorkCodeOut
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse
from app.schemas.user import (
    UserOut, UserUpdate, PasswordChange, EmailChange, AccountDelete,
)
from app.services.auth import hash_password, verify_password, create_access_token
from app.dependencies import get_current_user
from app.services.work_codes import add_default_codes

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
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
    add_default_codes(db, user.id)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return TokenResponse(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UserOut)
def update_me(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(current_user, field, value)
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
    projects = db.query(Project).filter(Project.user_id == current_user.id).all()
    reports = db.query(WeeklyReport).filter(WeeklyReport.user_id == current_user.id).all()
    codes = db.query(WorkCode).filter(WorkCode.user_id == current_user.id).all()
    data = {
        "exported_at": date.today().isoformat(),
        "user": UserOut.model_validate(current_user).model_dump(),
        "projects": [ProjectOut.model_validate(p).model_dump() for p in projects],
        "reports": [ReportOut.model_validate(r).model_dump() for r in reports],
        "work_codes": [WorkCodeOut.model_validate(c).model_dump() for c in codes],
    }
    filename = f"donego-export-{date.today().isoformat()}.json"
    return JSONResponse(
        content=jsonable_encoder(data),
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/me/delete", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    payload: AccountDelete,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Permanently delete the account and everything that belongs to it."""
    _check_password(current_user, payload.password)
    uid = current_user.id
    report_ids = [r.id for r in db.query(WeeklyReport.id).filter(WeeklyReport.user_id == uid)]
    if report_ids:
        db.query(WorkEntry).filter(WorkEntry.report_id.in_(report_ids)).delete(
            synchronize_session=False
        )
    db.query(WeeklyReport).filter(WeeklyReport.user_id == uid).delete(synchronize_session=False)
    db.query(Project).filter(Project.user_id == uid).delete(synchronize_session=False)
    db.query(WorkCode).filter(WorkCode.user_id == uid).delete(synchronize_session=False)
    db.query(Avatar).filter(Avatar.user_id == uid).delete(synchronize_session=False)
    db.query(User).filter(User.id == uid).delete(synchronize_session=False)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
