"""Startup housekeeping: admin flags from ADMIN_EMAILS and data retention."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.models.admin import AuditLog, PasswordReset
from app.models.support import SupportTicket
from app.models.user import User

SECURITY_ACTIONS = ("login_failed", "login_throttled")


def sync_admins(db: Session) -> None:
    """Give admin rights to every account listed in ADMIN_EMAILS."""
    emails = settings.admin_emails
    if not emails:
        return
    users = db.query(User).filter(func.lower(User.email).in_(emails)).all()
    for user in users:
        user.admin_flag = True
    db.commit()


def purge_old_rows(db: Session) -> None:
    """Retention: sign-in failures 30 days, other audit rows 12 months, old reset links and tickets."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    db.query(AuditLog).filter(
        AuditLog.action.in_(SECURITY_ACTIONS), AuditLog.at < now - timedelta(days=30)
    ).delete(synchronize_session=False)
    db.query(AuditLog).filter(AuditLog.at < now - timedelta(days=365)).delete(
        synchronize_session=False
    )
    db.query(PasswordReset).filter(PasswordReset.expires_at < now - timedelta(days=7)).delete(
        synchronize_session=False
    )
    # Closed support tickets with no activity for 24 months
    from app.services.accounts import delete_tickets
    old = db.query(SupportTicket.id).filter(
        SupportTicket.status == "closed", SupportTicket.last_message_at < now - timedelta(days=730)
    )
    delete_tickets(db, [t for (t,) in old])
    from app.models.firm import Notification
    db.query(Notification).filter(Notification.created_at < now - timedelta(days=90)).delete(
        synchronize_session=False
    )
    db.commit()
