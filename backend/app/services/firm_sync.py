"""Keep a company account's firm in step with its company details.

A Yritys or Toiminimi account that has a company name gets its firm automatically,
so other people can find it in the firm search and join it. Name and Y-tunnus edits
in Settings update the firm, and edits in the firm's own settings update the profile.
"""
import secrets

from sqlalchemy.orm import Session

from app.models.firm import OrgMember, Organization
from app.models.firm import OrgInvite
from app.models.user import User
from app.services import audit
from app.services.access import FIRM_ROLES
from app.services.accounts import utcnow

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
MAX_NAME = 120


def new_code() -> str:
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(10))


def _bid_taken(db: Session, business_id: str | None, org_id: int | None) -> bool:
    if not business_id:
        return False
    q = db.query(Organization.id).filter(Organization.business_id == business_id)
    if org_id is not None:
        q = q.filter(Organization.id != org_id)
    return q.first() is not None


def ensure_firm(db: Session, user: User) -> Organization | None:
    """Create or update the firm owned by `user` from the profile's company details.

    Does nothing for other roles or without a company name. A Y-tunnus that another
    firm already uses is never copied: a new firm is then not created at all, and an
    existing firm keeps its old Y-tunnus. The caller commits.
    """
    name = (user.company_name or "").strip()[:MAX_NAME]
    if user.role not in FIRM_ROLES or not name:
        return None
    org = db.query(Organization).filter(Organization.owner_id == user.id).first()
    if org is None:
        if _bid_taken(db, user.business_id, None):
            return None
        org = Organization(name=name, business_id=user.business_id, owner_id=user.id, invite_code=new_code())
        db.add(org)
        db.flush()
        db.add(OrgMember(org_id=org.id, user_id=user.id, role="owner", status="active", joined_at=utcnow()))
        audit.log(db, "firm_created", actor_id=user.id, details={"firm": name, "automatic": True})
        return org
    org.name = name
    if user.business_id != org.business_id and not _bid_taken(db, user.business_id, org.id):
        org.business_id = user.business_id
    return org


def sync_owner_profile(db: Session, org: Organization) -> None:
    """Firm name / Y-tunnus edited in the firm's settings: copy them to the owner's profile."""
    owner = db.get(User, org.owner_id)
    if owner is not None:
        owner.company_name = org.name
        owner.business_id = org.business_id


def backfill_firms(db: Session) -> int:
    """Startup: give every company account with a company name its firm. Returns how many were made."""
    owners = {uid for (uid,) in db.query(Organization.owner_id)}
    made = 0
    users = (
        db.query(User)
        .filter(User.role.in_(FIRM_ROLES), User.company_name.isnot(None), User.company_name != "")
        .order_by(User.id)
        .all()
    )
    for user in users:
        if user.id not in owners and ensure_firm(db, user) is not None:
            made += 1
    if made:
        db.commit()
    return made


def drop_managers(db: Session) -> int:
    """Startup: firms are run by their owner only, so earlier managers become workers."""
    n = db.query(OrgMember).filter(OrgMember.role == "manager").update({OrgMember.role: "worker"})
    db.query(OrgInvite).filter(OrgInvite.role == "manager").update({OrgInvite.role: "worker"})
    db.commit()
    return n
