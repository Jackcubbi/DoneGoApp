"""Audit log helpers: admin actions and security events."""
import json

from fastapi import Request
from sqlalchemy.orm import Session

from app.models.admin import AuditLog


def client_ip(request: Request | None) -> str | None:
    if request is None:
        return None
    # Behind nginx / Passenger the original address is in X-Forwarded-For
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


def log(
    db: Session,
    action: str,
    *,
    actor_id: int | None = None,
    target_user_id: int | None = None,
    email: str | None = None,
    details: dict | None = None,
    request: Request | None = None,
) -> None:
    """Add an audit row to the session; the caller commits."""
    db.add(
        AuditLog(
            action=action,
            actor_id=actor_id,
            target_user_id=target_user_id,
            email=email.lower() if email else None,
            details=json.dumps(details, ensure_ascii=False, default=str) if details else None,
            ip=client_ip(request),
        )
    )
