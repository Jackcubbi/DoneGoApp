"""Tables for the admin area: app settings, audit log, password reset links."""
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String, Text

from app.database import Base


def _now():
    return datetime.now(timezone.utc)


class AppSetting(Base):
    """One row per setting; value is JSON text."""

    __tablename__ = "app_settings"

    key = Column(String, primary_key=True)
    value = Column(Text, nullable=False)


class AuditLog(Base):
    """Admin actions and security events (failed sign-ins, password resets)."""

    __tablename__ = "audit_log"
    __table_args__ = (Index("ix_audit_action_at", "action", "at"),)

    id = Column(Integer, primary_key=True)
    at = Column(DateTime, default=_now, nullable=False)
    actor_id = Column(Integer, nullable=True)        # admin or user who acted; None for anonymous
    action = Column(String, nullable=False)
    target_user_id = Column(Integer, nullable=True)
    email = Column(String, nullable=True, index=True)  # sign-in events: the email that was tried
    details = Column(Text, nullable=True)            # JSON
    ip = Column(String, nullable=True)


class PasswordReset(Base):
    """Single-use reset link created by an admin; only a SHA-256 of the token is kept."""

    __tablename__ = "password_resets"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    token_hash = Column(String, nullable=False, unique=True)
    expires_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=_now)
