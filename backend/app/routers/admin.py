"""Platform admin: overview numbers, user management, app settings, audit log.

Admins see account data and counts only; report and project contents stay private.
"""
import hashlib
import json
import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy import func, or_, text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.dependencies import get_admin_user
from app.models.admin import AuditLog, PasswordReset
from app.models.project import Project
from app.models.firm import OrgMember, Organization
from app.models.user import User
from app.models.weekly_report import WeeklyReport
from app.schemas.user import (
    AdminFlag,
    AdminUserDetail,
    AdminUserRow,
    AppSettingsUpdate,
)
from app.services import app_settings, audit
from app.services.accounts import build_export, delete_user, export_filename, utcnow

router = APIRouter(prefix="/api/admin", tags=["admin"])

PAGE_SIZE = 25
RESET_LINK_HOURS = 24


# ── helpers ─────────────────────────────────────────────────────────────

def _counts(db: Session, user_ids: list[int]) -> tuple[dict, dict]:
    if not user_ids:
        return {}, {}
    projects = dict(
        db.query(Project.user_id, func.count(Project.id))
        .filter(Project.user_id.in_(user_ids)).group_by(Project.user_id).all()
    )
    reports = dict(
        db.query(WeeklyReport.user_id, func.count(WeeklyReport.id))
        .filter(WeeklyReport.user_id.in_(user_ids)).group_by(WeeklyReport.user_id).all()
    )
    return projects, reports


def _row(user: User, projects: dict, reports: dict, cls=AdminUserRow, **extra):
    return cls(
        id=user.id, name=user.name, surname=user.surname, email=user.email,
        phone=user.phone, role=user.role, is_admin=user.is_admin,
        is_protected_admin=user.is_protected_admin, is_blocked=bool(user.is_blocked),
        has_photo=bool(user.avatar_key), created_at=user.created_at,
        last_login_at=user.last_login_at,
        project_count=projects.get(user.id, 0), report_count=reports.get(user.id, 0),
        **extra,
    )


def _audit_dict(row: AuditLog, names: dict) -> dict:
    return {
        "id": row.id,
        "at": row.at,
        "action": row.action,
        "actor_id": row.actor_id,
        "actor": names.get(row.actor_id),
        "target_user_id": row.target_user_id,
        "target": names.get(row.target_user_id),
        "email": row.email,
        "details": json.loads(row.details) if row.details else None,
        "ip": row.ip,
    }


def _names(db: Session, rows: list[AuditLog]) -> dict:
    ids = {r.actor_id for r in rows} | {r.target_user_id for r in rows}
    ids.discard(None)
    if not ids:
        return {}
    return {u.id: f"{u.name} {u.surname}" for u in db.query(User).filter(User.id.in_(ids))}


def _is_admin_clause():
    """Admin flag set, or listed in ADMIN_EMAILS (always admins)."""
    emails = list(settings.admin_emails)
    if not emails:
        return User.admin_flag.is_(True)
    return or_(User.admin_flag.is_(True), func.lower(User.email).in_(emails))


def _target(db: Session, user_id: int, admin: User, *, allow_self=False,
            allow_protected=False) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if not allow_self and user.id == admin.id:
        raise HTTPException(status_code=400, detail="Not allowed on your own account")
    if user.is_protected_admin and not allow_protected:
        raise HTTPException(status_code=400, detail="Protected admin")
    return user


# ── overview ────────────────────────────────────────────────────────────

@router.get("/overview")
def overview(db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    now = utcnow()
    week_ago, month_ago = now - timedelta(days=7), now - timedelta(days=30)
    users = db.query(User)
    roles = dict(db.query(User.role, func.count(User.id)).group_by(User.role).all())

    # Signups per ISO week for the last 12 weeks, oldest first
    start = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    start -= timedelta(weeks=11)
    created = [c for (c,) in db.query(User.created_at).filter(User.created_at >= start)]
    weeks = []
    for i in range(12):
        ws = start + timedelta(weeks=i)
        iso = ws.isocalendar()
        weeks.append({
            "week": iso.week,
            "year": iso.year,
            "start": ws.date().isoformat(),
            "count": sum(1 for c in created if c and ws <= c.replace(tzinfo=None) < ws + timedelta(weeks=1)),
        })

    db_size = None
    if db.bind.dialect.name == "postgresql":
        db_size = db.execute(text("SELECT pg_database_size(current_database())")).scalar()

    return {
        "users_total": users.count(),
        "users_new_7d": users.filter(User.created_at >= week_ago).count(),
        "users_new_30d": users.filter(User.created_at >= month_ago).count(),
        "users_active_7d": users.filter(User.last_login_at >= week_ago).count(),
        "users_blocked": users.filter(User.is_blocked.is_(True)).count(),
        "admins": users.filter(_is_admin_clause()).count(),
        "roles": {(k or "none"): v for k, v in roles.items()},
        "reports_total": db.query(func.count(WeeklyReport.id)).scalar(),
        "reports_7d": db.query(func.count(WeeklyReport.id)).filter(WeeklyReport.created_at >= week_ago).scalar(),
        "projects_total": db.query(func.count(Project.id)).scalar(),
        "firms_total": db.query(func.count(Organization.id)).scalar(),
        "firm_members": db.query(func.count(OrgMember.id)).filter(OrgMember.status == "active").scalar(),
        "signups_by_week": weeks,
        "db_size_bytes": db_size,
    }


# ── users ───────────────────────────────────────────────────────────────

@router.get("/users")
def list_users(
    q: str = "",
    role: str = "",
    status: str = Query("", pattern="^(|active|blocked|admin|never)$"),
    sort: str = Query("created", pattern="^(created|last_login|name)$"),
    page: int = Query(1, ge=1),
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    query = db.query(User)
    if q.strip():
        like = f"%{q.strip().lower()}%"
        query = query.filter(or_(
            func.lower(User.name).like(like),
            func.lower(User.surname).like(like),
            func.lower(User.email).like(like),
            func.lower(User.company_name).like(like),
        ))
    if role == "none":
        query = query.filter(User.role.is_(None))
    elif role:
        query = query.filter(User.role == role)
    if status == "blocked":
        query = query.filter(User.is_blocked.is_(True))
    elif status == "active":
        query = query.filter(User.is_blocked.is_(False))
    elif status == "never":
        query = query.filter(User.last_login_at.is_(None))
    elif status == "admin":
        query = query.filter(_is_admin_clause())

    order = {
        "created": User.created_at.desc(),
        "last_login": User.last_login_at.desc(),
        "name": func.lower(User.surname),
    }[sort]
    total = query.count()
    users = query.order_by(order, User.id.desc()).offset((page - 1) * PAGE_SIZE).limit(PAGE_SIZE).all()
    projects, reports = _counts(db, [u.id for u in users])
    return {
        "total": total,
        "page": page,
        "page_size": PAGE_SIZE,
        "items": [_row(u, projects, reports) for u in users],
    }


@router.get("/users/{user_id}", response_model=AdminUserDetail)
def get_user(user_id: int, db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    projects, reports = _counts(db, [user.id])
    rows = (
        db.query(AuditLog)
        .filter(or_(AuditLog.target_user_id == user.id, AuditLog.actor_id == user.id))
        .order_by(AuditLog.at.desc()).limit(20).all()
    )
    names = _names(db, rows)
    avatar_url = f"/api/avatars/{user.avatar_key}.webp" if user.avatar_key else None
    return _row(
        user, projects, reports, cls=AdminUserDetail,
        company_name=user.company_name, business_id=user.business_id, vat_id=user.vat_id,
        address=user.address, iban=user.iban, employer=user.employer,
        invoicing_service=user.invoicing_service, avatar_url=avatar_url,
        audit=[_audit_dict(r, names) for r in rows],
    )


@router.post("/users/{user_id}/block")
def block_user(user_id: int, request: Request, db: Session = Depends(get_db),
               admin: User = Depends(get_admin_user)):
    user = _target(db, user_id, admin)
    user.is_blocked = True
    audit.log(db, "user_blocked", actor_id=admin.id, target_user_id=user.id, request=request)
    db.commit()
    return {"ok": True}


@router.post("/users/{user_id}/unblock")
def unblock_user(user_id: int, request: Request, db: Session = Depends(get_db),
                 admin: User = Depends(get_admin_user)):
    user = _target(db, user_id, admin)
    user.is_blocked = False
    audit.log(db, "user_unblocked", actor_id=admin.id, target_user_id=user.id, request=request)
    db.commit()
    return {"ok": True}


@router.post("/users/{user_id}/admin")
def set_admin(user_id: int, payload: AdminFlag, request: Request, db: Session = Depends(get_db),
              admin: User = Depends(get_admin_user)):
    user = _target(db, user_id, admin)
    user.admin_flag = payload.is_admin
    action = "admin_granted" if payload.is_admin else "admin_revoked"
    audit.log(db, action, actor_id=admin.id, target_user_id=user.id, request=request)
    db.commit()
    return {"ok": True}


@router.delete("/users/{user_id}")
def remove_user(user_id: int, request: Request, db: Session = Depends(get_db),
                admin: User = Depends(get_admin_user)):
    user = _target(db, user_id, admin)
    # Keep who was deleted readable in the log after the row is gone
    details = {"name": f"{user.name} {user.surname}", "email": user.email}
    delete_user(db, user, delete_firms=True)
    audit.log(db, "user_deleted", actor_id=admin.id, details=details, request=request)
    db.commit()
    return {"ok": True}


@router.get("/users/{user_id}/export")
def export_user(user_id: int, request: Request, db: Session = Depends(get_db),
                admin: User = Depends(get_admin_user)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    audit.log(db, "user_exported", actor_id=admin.id, target_user_id=user.id, request=request)
    db.commit()
    return JSONResponse(
        content=build_export(db, user),
        headers={"Content-Disposition": f'attachment; filename="{export_filename()}"'},
    )


@router.post("/users/{user_id}/reset-link")
def create_reset_link(user_id: int, request: Request, db: Session = Depends(get_db),
                      admin: User = Depends(get_admin_user)):
    user = _target(db, user_id, admin, allow_self=True, allow_protected=True)
    token = secrets.token_urlsafe(32)
    expires = utcnow() + timedelta(hours=RESET_LINK_HOURS)
    # Older unused links for the same user stop working
    db.query(PasswordReset).filter(
        PasswordReset.user_id == user.id, PasswordReset.used_at.is_(None)
    ).update({PasswordReset.expires_at: utcnow()}, synchronize_session=False)
    db.add(PasswordReset(
        user_id=user.id, token_hash=hashlib.sha256(token.encode()).hexdigest(), expires_at=expires,
    ))
    audit.log(db, "reset_link_created", actor_id=admin.id, target_user_id=user.id, request=request)
    db.commit()
    return {"path": f"/reset-password?token={token}", "expires_at": expires}


# ── settings ────────────────────────────────────────────────────────────

@router.get("/settings")
def get_settings(db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    return app_settings.get_all(db)


@router.put("/settings")
def put_settings(payload: AppSettingsUpdate, request: Request, db: Session = Depends(get_db),
                 admin: User = Depends(get_admin_user)):
    changes = payload.model_dump(exclude_none=True)
    diff = app_settings.update(db, changes)
    if diff:
        audit.log(db, "settings_changed", actor_id=admin.id, details=diff, request=request)
    db.commit()
    return app_settings.get_all(db)


# ── audit log ───────────────────────────────────────────────────────────

@router.get("/audit")
def get_audit(
    action: str = "",
    user_id: int | None = None,
    page: int = Query(1, ge=1),
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action == action)
    if user_id is not None:
        query = query.filter(or_(AuditLog.target_user_id == user_id, AuditLog.actor_id == user_id))
    total = query.count()
    rows = query.order_by(AuditLog.at.desc(), AuditLog.id.desc()) \
        .offset((page - 1) * PAGE_SIZE).limit(PAGE_SIZE).all()
    names = _names(db, rows)
    return {
        "total": total,
        "page": page,
        "page_size": PAGE_SIZE,
        "items": [_audit_dict(r, names) for r in rows],
    }
