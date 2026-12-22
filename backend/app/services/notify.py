"""In-app notifications (the app can't send email yet)."""
import json

from sqlalchemy.orm import Session

from app.models.firm import Notification, OrgInvite, OrgMember, Organization

MANAGE_ROLES = ("owner",)  # only owners run firms for now


def notify(db: Session, user_ids, type_: str, **data) -> None:
    """Add a notification for each user; the caller commits. Data: names and ids only."""
    payload = json.dumps(data, ensure_ascii=False, default=str)
    for uid in {u for u in user_ids if u}:
        db.add(Notification(user_id=uid, type=type_, data=payload))


def manager_ids(db: Session, org_id: int, *, exclude: int | None = None) -> list[int]:
    rows = (
        db.query(OrgMember.user_id)
        .filter(OrgMember.org_id == org_id, OrgMember.status == "active", OrgMember.role.in_(MANAGE_ROLES))
        .all()
    )
    return [uid for (uid,) in rows if uid != exclude]


def notify_open_invites(db: Session, user) -> None:
    """A new account sees the firm invites that were waiting for its email."""
    rows = (
        db.query(OrgInvite, Organization)
        .join(Organization, Organization.id == OrgInvite.org_id)
        .filter(OrgInvite.email == user.email.lower(), OrgInvite.accepted_at.is_(None), OrgInvite.declined_at.is_(None))
        .all()
    )
    for inv, org in rows:
        notify(db, [user.id], "firm_invite", org_id=org.id, org=org.name, invite_id=inv.id)
