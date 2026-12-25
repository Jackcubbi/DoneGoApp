"""Firms: members, invites and join codes (phase 1), firm projects and report review
(phase 2), and shared sites with subcontractor firms (phase 3)."""
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, get_download_user
from app.models.firm import OrgInvite, OrgMember, Organization, ProjectMember, SiteLink
from app.models.project import Project
from app.models.time_entry import TimeEntry
from app.services import timer as timer_svc
from app.models.user import User
from app.models.weekly_report import WeeklyReport
from app.schemas.project import ProjectCreate, main_contractor_name
from app.services.pricing import (apply_prices, delete_price_items, drop_member_prices, entry_m2, rated_project,
                                  report_amount)
from app.schemas.user import valid_business_id
from app.services import audit, ratelimit
from app.services.access import JOINER_ROLES, MANAGE, is_paused, membership, paused_org_ids, require_active_firm, require_member
from app.services.audit import client_ip
from app.services.firm_sync import FIRM_ROLES, new_code, sync_owner_profile
from app.services.accounts import utcnow
from app.services.notify import manager_ids, notify

router = APIRouter(prefix="/api/firms", tags=["firms"])

MAX_MEMBERS = 200
MAX_OPEN_INVITES = 50
MAX_JOIN_REQUESTS_PER_DAY = 20
SEARCH_LIMIT = 10           # results per search
SEARCH_RATE = (60, 600)     # searches per window (seconds), per IP or per user


def _full_name(u: User | None) -> str:
    return f"{u.name} {u.surname}".strip() if u else ""


def _fill_employer(db: Session, user_id: int, org: Organization) -> None:
    """An employee who joins a firm gets it as their employer, unless they already named one."""
    u = db.get(User, user_id)
    if u and u.role == "employee" and not (u.employer or "").strip():
        u.employer = org.name


def mask_email(email: str) -> str:
    """'ville@gmail.com' -> 'v***@gmail.com': enough to recognise, not enough to contact."""
    local, _, domain = (email or "").partition("@")
    return f"{local[:1]}***@{domain}" if domain else "***"


# ── schemas ──────────────────────────────────────────────────────────────

class FirmIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    business_id: str | None = None

    @field_validator("name")
    @classmethod
    def _name(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("Name required")
        return v

    @field_validator("business_id")
    @classmethod
    def _bid(cls, v):
        v = (v or "").strip() or None
        if v is not None and not valid_business_id(v):
            raise ValueError("Invalid business ID")
        return v


class InviteIn(BaseModel):
    """Invite by email, or by a person picked from the people search (user_id)."""
    email: EmailStr | None = None
    user_id: int | None = None
    role: Literal["worker"] = "worker"  # only owners run firms for now

    @model_validator(mode="after")
    def _one_target(self):
        if (self.email is None) == (self.user_id is None):
            raise ValueError("Give either email or user_id")
        return self


class RoleIn(BaseModel):
    role: Literal["worker"]


class JoinOpenIn(BaseModel):
    join_open: bool


class TimerOnIn(BaseModel):
    timer_enabled: bool


class TransferIn(BaseModel):
    user_id: int


# ── helpers ──────────────────────────────────────────────────────────────

def _member_count(db: Session, org_id: int) -> int:
    return db.query(func.count(OrgMember.id)).filter(OrgMember.org_id == org_id, OrgMember.status == "active").scalar()


def _firm_out(db: Session, org: Organization, member: OrgMember | None) -> dict:
    owner = db.get(User, org.owner_id)
    data = {
        "id": org.id,
        "name": org.name,
        "business_id": org.business_id,
        "owner": _full_name(owner),
        "my_role": member.role if member else None,
        "my_status": member.status if member else None,
        "member_count": _member_count(db, org.id),
        "paused": is_paused(db, org),
    }
    if member and member.status == "active" and member.role in MANAGE:
        data["invite_code"] = org.invite_code
        data["join_open"] = bool(org.join_open)
        data["timer_enabled"] = bool(org.timer_enabled)
    return data


def _open_invites_for(db: Session, email: str):
    return (
        db.query(OrgInvite, Organization)
        .join(Organization, Organization.id == OrgInvite.org_id)
        .filter(OrgInvite.email == email.lower(), OrgInvite.accepted_at.is_(None), OrgInvite.declined_at.is_(None))
        .order_by(OrgInvite.created_at.desc())
        .all()
    )


def _drop_from_firm_projects(db: Session, org_id: int, user_id: int) -> None:
    project_ids = [pid for (pid,) in db.query(Project.id).filter(Project.org_id == org_id)]
    if project_ids:
        db.query(ProjectMember).filter(
            ProjectMember.user_id == user_id, ProjectMember.project_id.in_(project_ids)
        ).delete(synchronize_session=False)
        drop_member_prices(db, user_id, project_ids)  # their own prices there


def delete_firm(db: Session, org: Organization) -> None:
    """Remove a firm. Workers keep their reports (detached from the deleted projects)."""
    project_ids = [pid for (pid,) in db.query(Project.id).filter(Project.org_id == org.id)]
    if project_ids:
        db.query(WeeklyReport).filter(WeeklyReport.project_id.in_(project_ids)).update(
            {WeeklyReport.project_id: None}, synchronize_session=False
        )
        db.query(ProjectMember).filter(ProjectMember.project_id.in_(project_ids)).delete(synchronize_session=False)
        # Timer runs: open ones end with the firm, finished ones lose the project link
        db.query(TimeEntry).filter(TimeEntry.project_id.in_(project_ids),
                                   TimeEntry.status.in_(("running", "paused"))).delete(synchronize_session=False)
        db.query(TimeEntry).filter(TimeEntry.project_id.in_(project_ids)).update(
            {TimeEntry.project_id: None}, synchronize_session=False)
        # Subcontractors keep their own child projects, unlinked
        db.query(Project).filter(Project.parent_project_id.in_(project_ids)).update(
            {Project.parent_project_id: None}, synchronize_session=False
        )
        db.query(SiteLink).filter(
            (SiteLink.parent_project_id.in_(project_ids)) | (SiteLink.child_project_id.in_(project_ids))
        ).delete(synchronize_session=False)
    db.query(SiteLink).filter(SiteLink.sub_org_id == org.id).delete(synchronize_session=False)
    if project_ids:
        delete_price_items(db, project_ids)
        db.query(Project).filter(Project.id.in_(project_ids)).delete(synchronize_session=False)
    db.query(OrgInvite).filter(OrgInvite.org_id == org.id).delete(synchronize_session=False)
    db.query(OrgMember).filter(OrgMember.org_id == org.id).delete(synchronize_session=False)
    db.delete(org)


# ── my firms, create ─────────────────────────────────────────────────────

@router.get("/mine")
def my_firms(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = (
        db.query(OrgMember, Organization)
        .join(Organization, Organization.id == OrgMember.org_id)
        .filter(OrgMember.user_id == user.id)
        .order_by(Organization.name)
        .all()
    )
    return {
        "can_create": user.role in FIRM_ROLES
        and not db.query(Organization.id).filter(Organization.owner_id == user.id).first(),
        "firms": [_firm_out(db, org, m) for m, org in rows],
        "invites": [
            {"id": inv.id, "org": {"id": org.id, "name": org.name}, "role": inv.role, "created_at": inv.created_at}
            for inv, org in _open_invites_for(db, user.email)
        ],
    }


@router.post("", status_code=201)
def create_firm(
    payload: FirmIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    if user.role not in FIRM_ROLES:
        raise HTTPException(status_code=403, detail="Only companies and sole traders can create a firm")
    if db.query(Organization.id).filter(Organization.owner_id == user.id).first():
        raise HTTPException(status_code=409, detail="You already have a firm")
    if payload.business_id and db.query(Organization.id).filter(Organization.business_id == payload.business_id).first():
        raise HTTPException(status_code=409, detail="Business ID already registered")
    org = Organization(name=payload.name, business_id=payload.business_id, owner_id=user.id, invite_code=new_code())
    db.add(org)
    db.flush()
    now = utcnow()
    db.add(OrgMember(org_id=org.id, user_id=user.id, role="owner", status="active", joined_at=now))
    sync_owner_profile(db, org)
    audit.log(db, "firm_created", actor_id=user.id, details={"firm": org.name}, request=request)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Business ID already registered")
    return _firm_out(db, org, membership(db, user.id, org.id))


# ── join with a code ─────────────────────────────────────────────────────

def _org_by_code(db: Session, code: str) -> Organization:
    org = db.query(Organization).filter(Organization.invite_code == code.strip().upper()).first()
    if not org:
        raise HTTPException(status_code=404, detail="Invalid code")
    return org


@router.get("/join/{code}")
def join_preview(code: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org = _org_by_code(db, code)
    m = membership(db, user.id, org.id, active=False)
    return {"id": org.id, "name": org.name, "join_open": bool(org.join_open) and not is_paused(db, org),
            "my_status": m.status if m else None}


def request_join(db: Session, user: User, org: Organization) -> dict:
    """Send a join request (pending member) and notify the firm. The caller commits."""
    existing = membership(db, user.id, org.id, active=False)
    if existing:
        return {"status": existing.status, "org": {"id": org.id, "name": org.name}}
    if not org.join_open or is_paused(db, org):
        raise HTTPException(status_code=403, detail="Joining is closed")
    since = utcnow() - timedelta(days=1)
    recent = (
        db.query(func.count(OrgMember.id))
        .filter(OrgMember.user_id == user.id, OrgMember.invited_by.is_(None), OrgMember.created_at >= since)
        .scalar()
    )
    if recent >= MAX_JOIN_REQUESTS_PER_DAY:
        raise HTTPException(status_code=429, detail="Too many join requests")
    if _member_count(db, org.id) >= MAX_MEMBERS:
        raise HTTPException(status_code=409, detail="Firm is full")
    db.add(OrgMember(org_id=org.id, user_id=user.id, role="worker", status="pending"))
    notify(db, manager_ids(db, org.id), "join_request", org_id=org.id, org=org.name, user=_full_name(user))
    return {"status": "pending", "org": {"id": org.id, "name": org.name}}


@router.post("/join/{code}")
def join(code: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    result = request_join(db, user, _org_by_code(db, code))
    db.commit()
    return result


# ── firm search (public: used on the sign-up page) ───────────────────────

@router.get("/search")
def search_firms(request: Request, q: str = "", db: Session = Depends(get_db)):
    q = q.strip()
    if len(q) < 2:
        return []
    ratelimit.check(f"firm-search:{client_ip(request)}", *SEARCH_RATE)
    cond = func.lower(Organization.name).contains(q.lower(), autoescape=True)
    if q[0].isdigit():
        cond = cond | Organization.business_id.startswith(q, autoescape=True)
    rows = (
        db.query(Organization)
        .filter(Organization.join_open.is_(True), Organization.id.notin_(paused_org_ids(db) or {-1}), cond)
        .order_by(Organization.name)
        .limit(SEARCH_LIMIT)
        .all()
    )
    return [{"id": o.id, "name": o.name, "business_id": o.business_id} for o in rows]


@router.post("/{org_id}/request")
def request_to_join(org_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org = db.get(Organization, org_id)
    if not org:
        raise HTTPException(status_code=404, detail="Firm not found")
    result = request_join(db, user, org)
    db.commit()
    return result


# ── invites (in-app, by email) ───────────────────────────────────────────

def _my_invite(db: Session, user: User, invite_id: int) -> tuple[OrgInvite, Organization]:
    inv = db.get(OrgInvite, invite_id)
    if not inv or inv.email != user.email.lower() or inv.accepted_at or inv.declined_at:
        raise HTTPException(status_code=404, detail="Invite not found")
    return inv, db.get(Organization, inv.org_id)


@router.post("/invites/{invite_id}/accept")
def accept_invite(invite_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    inv, org = _my_invite(db, user, invite_id)
    require_active_firm(db, org)
    now = utcnow()
    m = membership(db, user.id, org.id, active=False)
    if m:
        if m.role != "owner":
            m.role = inv.role
        m.status = "active"
        m.joined_at = m.joined_at or now
    else:
        db.add(OrgMember(org_id=org.id, user_id=user.id, role=inv.role, status="active",
                         invited_by=inv.created_by, joined_at=now))
    inv.accepted_at = now
    _fill_employer(db, user.id, org)
    notify(db, manager_ids(db, org.id), "invite_accepted", org_id=org.id, org=org.name, user=_full_name(user))
    db.commit()
    return _firm_out(db, org, membership(db, user.id, org.id))


@router.post("/invites/{invite_id}/decline", status_code=204)
def decline_invite(invite_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    inv, _ = _my_invite(db, user, invite_id)
    inv.declined_at = utcnow()
    db.commit()


# ── one firm ─────────────────────────────────────────────────────────────

@router.get("/{org_id}")
def get_firm(org_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org, m = require_member(db, user, org_id)
    return _firm_out(db, org, m)


@router.put("/{org_id}")
def update_firm(
    org_id: int, payload: FirmIn, request: Request,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    org, m = require_member(db, user, org_id, MANAGE)
    if payload.business_id and payload.business_id != org.business_id and (
        db.query(Organization.id).filter(Organization.business_id == payload.business_id).first()
    ):
        raise HTTPException(status_code=409, detail="Business ID already registered")
    org.name, org.business_id = payload.name, payload.business_id
    sync_owner_profile(db, org)  # the owner's company details follow the firm
    audit.log(db, "firm_updated", actor_id=user.id, details={"firm": org.name}, request=request)
    db.commit()
    return _firm_out(db, org, m)


@router.delete("/{org_id}", status_code=204)
def remove_firm(org_id: int, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org, _ = require_member(db, user, org_id, {"owner"})
    members = [uid for (uid,) in db.query(OrgMember.user_id).filter(OrgMember.org_id == org.id, OrgMember.status == "active")]
    notify(db, [u for u in members if u != user.id], "firm_deleted", org=org.name)
    audit.log(db, "firm_deleted", actor_id=user.id, details={"firm": org.name}, request=request)
    delete_firm(db, org)
    db.commit()


@router.post("/{org_id}/invite-code/rotate")
def rotate_code(org_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org, m = require_member(db, user, org_id, MANAGE)
    org.invite_code = new_code()
    db.commit()
    return _firm_out(db, org, m)


@router.put("/{org_id}/join-open")
def set_join_open(org_id: int, payload: JoinOpenIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org, m = require_member(db, user, org_id, MANAGE)
    org.join_open = payload.join_open
    db.commit()
    return _firm_out(db, org, m)


@router.put("/{org_id}/timer")
def set_timer_enabled(org_id: int, payload: TimerOnIn, request: Request,
                      db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The firm's timer (Ajastin) on or off: off refuses new starts, running ones can still stop."""
    org, m = require_member(db, user, org_id, MANAGE)
    if bool(org.timer_enabled) != payload.timer_enabled:
        org.timer_enabled = payload.timer_enabled
        audit.log(db, "firm_timer", actor_id=user.id, details={"firm": org.name, "on": payload.timer_enabled},
                  request=request)
    db.commit()
    return _firm_out(db, org, m)


@router.get("/{org_id}/timers/live")
def live_timers(org_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Who is working now: the open timer runs on the firm's projects."""
    org, _ = require_member(db, user, org_id, MANAGE)
    now = timer_svc.utcnow()
    rows = (db.query(TimeEntry, Project, User)
            .join(Project, Project.id == TimeEntry.project_id)
            .join(User, User.id == TimeEntry.user_id)
            .filter(Project.org_id == org.id, TimeEntry.status.in_(timer_svc.OPEN))
            .order_by(TimeEntry.started_at).all())
    return [{
        "id": e.id,
        "user_id": u.id,
        "worker": _full_name(u),
        "avatar_key": u.avatar_key,
        "project_id": p.id,
        "project": p.name,
        "started_at": e.started_at.isoformat() + "Z",
        "on_break": e.status == "paused",
        "worked_seconds": timer_svc.worked_seconds(e, now),
        "location": {"lat": e.start_lat, "lng": e.start_lng} if e.start_lat is not None else None,
    } for e, p, u in rows]


# ── members ──────────────────────────────────────────────────────────────

@router.get("/{org_id}/members")
def list_members(org_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org, _ = require_member(db, user, org_id, MANAGE)
    rows = (
        db.query(OrgMember, User)
        .join(User, User.id == OrgMember.user_id)
        .filter(OrgMember.org_id == org.id)
        .order_by(User.name, User.surname)
        .all()
    )
    order = {"owner": 0, "manager": 1, "worker": 2}
    members = [
        {
            "user_id": u.id, "name": _full_name(u), "email": u.email, "role": m.role, "status": m.status,
            "account_role": u.role, "avatar_url": f"/api/avatars/{u.avatar_key}.webp" if u.avatar_key else None,
            "joined_at": m.joined_at, "requested_at": m.created_at,
        }
        for m, u in rows
    ]
    members.sort(key=lambda r: (r["status"] != "pending", order.get(r["role"], 9), r["name"].lower()))
    invites = (
        db.query(OrgInvite)
        .filter(OrgInvite.org_id == org.id, OrgInvite.accepted_at.is_(None), OrgInvite.declined_at.is_(None))
        .order_by(OrgInvite.created_at.desc())
        .all()
    )
    people = {u.id: u for u in db.query(User).filter(User.id.in_([i.user_id for i in invites if i.user_id])).all()}

    def invite_out(i: OrgInvite) -> dict:
        person = people.get(i.user_id) if i.user_id else None
        if person:  # picked from the people search: the full email isn't the firm's to see yet
            return {"id": i.id, "name": _full_name(person), "email": mask_email(i.email), "role": i.role,
                    "created_at": i.created_at}
        return {"id": i.id, "email": i.email, "role": i.role, "created_at": i.created_at}

    return {"members": members, "invites": [invite_out(i) for i in invites]}


def _findable_people(db: Session, org: Organization, me: User):
    """Accounts a firm may find and invite: opted in, worker roles, not blocked, not already in the firm."""
    in_firm = db.query(OrgMember.user_id).filter(OrgMember.org_id == org.id)
    return db.query(User).filter(
        User.discoverable.is_(True),
        User.role.in_(JOINER_ROLES),
        User.is_blocked.is_(False),
        User.id != me.id,
        ~User.id.in_(in_firm),
    )


@router.get("/{org_id}/people")
def search_people(org_id: int, q: str = "", db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org, _ = require_member(db, user, org_id, MANAGE)
    q = q.strip()
    if len(q) < 2:
        return []
    ratelimit.check(f"people-search:{user.id}", *SEARCH_RATE)
    full = func.lower(User.name + " " + User.surname)
    rows = (
        _findable_people(db, org, user)
        .filter(full.contains(q.lower(), autoescape=True))
        .order_by(User.name, User.surname)
        .limit(SEARCH_LIMIT)
        .all()
    )
    invited = {
        uid for (uid,) in db.query(OrgInvite.user_id).filter(
            OrgInvite.org_id == org.id, OrgInvite.user_id.in_([u.id for u in rows]),
            OrgInvite.accepted_at.is_(None), OrgInvite.declined_at.is_(None),
        )
    }
    return [
        {"id": u.id, "name": _full_name(u), "role": u.role, "email_masked": mask_email(u.email),
         "avatar_url": f"/api/avatars/{u.avatar_key}.webp" if u.avatar_key else None, "invited": u.id in invited}
        for u in rows
    ]


@router.post("/{org_id}/invites", status_code=201)
def invite(
    org_id: int, payload: InviteIn, request: Request,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    org, me = require_member(db, user, org_id, MANAGE)
    if payload.user_id is not None:
        invitee = _findable_people(db, org, user).filter(User.id == payload.user_id).first()
        if not invitee:
            raise HTTPException(status_code=404, detail="Person not found")
        email = invitee.email.lower()
    else:
        email = payload.email.lower()
        invitee = db.query(User).filter(func.lower(User.email) == email).first()
    if invitee and membership(db, invitee.id, org.id):
        raise HTTPException(status_code=409, detail="Already a member")
    inv = (
        db.query(OrgInvite)
        .filter(OrgInvite.org_id == org.id, OrgInvite.email == email,
                OrgInvite.accepted_at.is_(None), OrgInvite.declined_at.is_(None))
        .first()
    )
    if inv:
        inv.role = payload.role
        if payload.user_id is not None:
            inv.user_id = payload.user_id
    else:
        open_count = (
            db.query(func.count(OrgInvite.id))
            .filter(OrgInvite.org_id == org.id, OrgInvite.accepted_at.is_(None), OrgInvite.declined_at.is_(None))
            .scalar()
        )
        if open_count >= MAX_OPEN_INVITES:
            raise HTTPException(status_code=429, detail="Too many open invites")
        inv = OrgInvite(org_id=org.id, email=email, user_id=payload.user_id, role=payload.role, created_by=user.id)
        db.add(inv)
        db.flush()
        if invitee:
            notify(db, [invitee.id], "firm_invite", org_id=org.id, org=org.name, invite_id=inv.id)
    audit.log(db, "firm_invite", actor_id=user.id, email=email, target_user_id=invitee.id if invitee else None,
              details={"firm": org.name, "role": payload.role}, request=request)
    db.commit()
    by_search = payload.user_id is not None
    return {"id": inv.id, "email": mask_email(inv.email) if by_search else inv.email, "role": inv.role,
            "created_at": inv.created_at, "has_account": invitee is not None,
            "name": _full_name(invitee) if by_search else None}


@router.delete("/{org_id}/invites/{invite_id}", status_code=204)
def cancel_invite(org_id: int, invite_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org, _ = require_member(db, user, org_id, MANAGE)
    inv = db.query(OrgInvite).filter(OrgInvite.id == invite_id, OrgInvite.org_id == org.id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Invite not found")
    db.delete(inv)
    db.commit()


def _target_member(db: Session, org_id: int, user_id: int, *, active: bool = False) -> OrgMember:
    m = membership(db, user_id, org_id, active=active)
    if not m:
        raise HTTPException(status_code=404, detail="Member not found")
    return m


@router.post("/{org_id}/members/{user_id}/approve")
def approve_member(
    org_id: int, user_id: int, request: Request,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    org, _ = require_member(db, user, org_id, MANAGE)
    m = _target_member(db, org.id, user_id)
    if m.status != "pending":
        raise HTTPException(status_code=400, detail="Not a join request")
    if _member_count(db, org.id) >= MAX_MEMBERS:
        raise HTTPException(status_code=409, detail="Firm is full")
    m.status, m.joined_at, m.invited_by = "active", utcnow(), user.id
    _fill_employer(db, user_id, org)
    notify(db, [user_id], "join_approved", org_id=org.id, org=org.name)
    audit.log(db, "firm_member_approved", actor_id=user.id, target_user_id=user_id,
              details={"firm": org.name}, request=request)
    db.commit()
    return {"status": "active"}


@router.put("/{org_id}/members/{user_id}/role")
def change_role(
    org_id: int, user_id: int, payload: RoleIn, request: Request,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    org, _ = require_member(db, user, org_id, {"owner"})
    m = _target_member(db, org.id, user_id, active=True)
    if m.role == "owner":
        raise HTTPException(status_code=400, detail="Use transfer to change the owner")
    m.role = payload.role
    audit.log(db, "firm_role_changed", actor_id=user.id, target_user_id=user_id,
              details={"firm": org.name, "role": payload.role}, request=request)
    db.commit()
    return {"role": m.role}


@router.delete("/{org_id}/members/{user_id}", status_code=204)
def remove_member(
    org_id: int, user_id: int, request: Request,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    org, me = require_member(db, user, org_id, MANAGE)
    m = _target_member(db, org.id, user_id)
    if m.role == "owner" or user_id == user.id:
        raise HTTPException(status_code=400, detail="Can't remove this member")
    was_active = m.status == "active"
    _drop_from_firm_projects(db, org.id, user_id)
    db.delete(m)
    if was_active:
        notify(db, [user_id], "removed_from_firm", org=org.name)
        audit.log(db, "firm_member_removed", actor_id=user.id, target_user_id=user_id,
                  details={"firm": org.name}, request=request)
    db.commit()


@router.post("/{org_id}/leave", status_code=204)
def leave(org_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    m = membership(db, user.id, org_id, active=False)
    if not m:
        raise HTTPException(status_code=404, detail="Firm not found")
    if m.role == "owner":
        raise HTTPException(status_code=400, detail="Transfer or delete your firm first")
    org = db.get(Organization, org_id)
    _drop_from_firm_projects(db, org_id, user.id)
    db.delete(m)
    if m.status == "active":
        notify(db, manager_ids(db, org_id), "member_left", org_id=org_id, org=org.name, user=_full_name(user))
    db.commit()


@router.post("/{org_id}/transfer")
def transfer(
    org_id: int, payload: TransferIn, request: Request,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    org, me = require_member(db, user, org_id, {"owner"})
    target = _target_member(db, org.id, payload.user_id, active=True)
    if target.user_id == user.id:
        raise HTTPException(status_code=400, detail="Already the owner")
    if db.query(Organization.id).filter(Organization.owner_id == target.user_id).first():
        raise HTTPException(status_code=409, detail="That person already owns a firm")
    if db.get(User, target.user_id).role not in FIRM_ROLES:
        raise HTTPException(status_code=409, detail="That person can't own a firm")
    target.role, me.role, org.owner_id = "owner", "worker", target.user_id
    notify(db, [target.user_id], "firm_transferred", org_id=org.id, org=org.name)
    audit.log(db, "firm_transferred", actor_id=user.id, target_user_id=target.user_id,
              details={"firm": org.name}, request=request)
    db.commit()
    return _firm_out(db, org, me)


# ═══ Phase 2: firm projects and report review ═══════════════════════════

class AssignIn(BaseModel):
    user_ids: list[int]


class CommentIn(BaseModel):
    comment: str | None = Field(default=None, max_length=1000)


def _num(v) -> float:
    try:
        return float(str(v).replace(",", ".")) if v not in (None, "") else 0.0
    except (TypeError, ValueError):
        return 0.0


def _totals(report: WeeklyReport) -> tuple[float, float]:
    return (
        round(sum(_num(e.hours) for e in report.entries), 2),
        round(sum(entry_m2(e) for e in report.entries), 2),  # plain m² and whole m² items
    )


def _worker(db: Session, report: WeeklyReport) -> dict:
    u = db.get(User, report.user_id) if report.user_id else None
    return {"id": u.id if u else None, "name": _full_name(u) if u else (report.worker_name or "")}


def _report_row(db: Session, report: WeeklyReport, projects: dict[int, Project], *, priced: bool = True) -> dict:
    hours, area = _totals(report)
    p = projects.get(report.project_id)
    return {
        # The week's earnings for the firm that set the prices (not for a main contractor)
        "amount": report_amount(report, rated_project(db, p, report.user_id)) if priced else None,
        "id": report.id, "week_number": report.week_number, "year": report.year,
        "project": {"id": p.id, "name": p.name, "project_code": p.project_code} if p else None,
        "worker": _worker(db, report), "hours": hours, "area": area,
        "review_status": report.review_status, "submitted_at": report.submitted_at,
        "reviewed_at": report.reviewed_at, "review_comment": report.review_comment,
        "contractor_status": report.contractor_status, "contractor_comment": report.contractor_comment,
        "forwarded_at": report.forwarded_at,
    }


def _report_detail(db: Session, report: WeeklyReport, project: Project | None, *, priced: bool = True) -> dict:
    """A report for a firm's managers. `priced=False` (a main contractor looking at a
    subcontractor's report) hides the subcontractor's own prices."""
    from app.routers.reports import _get_wc_map
    from app.schemas.report import ReportOut

    rated = rated_project(db, project, report.user_id)  # the author's own hour price
    data = apply_prices(ReportOut.model_validate(report).model_dump(), report, rated, priced)
    data["amount"] = report_amount(report, rated) if priced else None
    data["worker"] = _worker(db, report)
    data["project"] = (
        {"id": project.id, "name": project.name, "project_code": project.project_code,
         "address": project.address} if project else None
    )
    wc = _get_wc_map(db, report.user_id) if report.user_id else {}
    data["work_codes"] = {str(k): v for k, v in wc.items()}
    data["hours"], data["area"] = _totals(report)
    return data


def _report_pdf_bytes(db: Session, report: WeeklyReport, priced: bool) -> bytes:
    from types import SimpleNamespace

    from app.routers.reports import _get_wc_map, _translate_entries
    from app.services.pdf import generate_report_pdf

    author = db.get(User, report.user_id) if report.user_id else None
    who = author or SimpleNamespace(name=report.worker_name or "", surname="")
    wc = _get_wc_map(db, report.user_id) if report.user_id else {}
    _translate_entries(db, report.entries)
    project = db.get(Project, report.project_id) if report.project_id else None
    return generate_report_pdf(report, wc, who, show_prices=priced,
                               project=rated_project(db, project, report.user_id))


def _pdf_response(db: Session, report: WeeklyReport, *, priced: bool = True):
    from fastapi.responses import Response

    pdf = _report_pdf_bytes(db, report, priced)
    name = f"report_week{report.week_number}_{report.year}.pdf"
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


def _firm_report(db: Session, org_id: int, report_id: int) -> tuple[WeeklyReport, Project]:
    """A report the firm may see: on its projects and no longer a draft."""
    report = db.get(WeeklyReport, report_id)
    project = db.get(Project, report.project_id) if report and report.project_id else None
    if not report or not project or project.org_id != org_id or report.review_status is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return report, project


@router.get("/{org_id}/projects")
def firm_projects(org_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org, _ = require_member(db, user, org_id, MANAGE)
    from app.routers.projects import project_out

    projects = db.query(Project).filter(Project.org_id == org.id).order_by(Project.created_at.desc()).all()
    assigned: dict[int, list[int]] = {}
    for pm in db.query(ProjectMember).filter(ProjectMember.project_id.in_([p.id for p in projects] or [-1])):
        assigned.setdefault(pm.project_id, []).append(pm.user_id)
    waiting = dict(
        db.query(WeeklyReport.project_id, func.count(WeeklyReport.id))
        .filter(WeeklyReport.project_id.in_([p.id for p in projects] or [-1]), WeeklyReport.review_status == "submitted")
        .group_by(WeeklyReport.project_id)
        .all()
    )
    out = []
    for p in projects:
        row = project_out(db, p, {org.id})
        row["member_ids"] = assigned.get(p.id, [])
        row["waiting"] = waiting.get(p.id, 0)
        out.append(row)
    return out


@router.post("/{org_id}/projects", status_code=201)
def create_firm_project(
    org_id: int, payload: ProjectCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    from app.routers.projects import project_out

    org, _ = require_member(db, user, org_id, MANAGE)
    project = Project(user_id=user.id, org_id=org.id, **payload.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return project_out(db, project, {org.id}) | {"member_ids": [], "waiting": 0}


@router.put("/{org_id}/projects/{project_id}/members")
def assign_members(
    org_id: int, project_id: int, payload: AssignIn,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    org, _ = require_member(db, user, org_id, MANAGE)
    project = db.query(Project).filter(Project.id == project_id, Project.org_id == org.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    active = {
        uid for (uid,) in db.query(OrgMember.user_id).filter(OrgMember.org_id == org.id, OrgMember.status == "active")
    }
    wanted = set(payload.user_ids) & active
    current = {pm.user_id for pm in db.query(ProjectMember).filter(ProjectMember.project_id == project.id)}
    for uid in current - wanted:
        db.query(ProjectMember).filter(ProjectMember.project_id == project.id, ProjectMember.user_id == uid).delete()
        drop_member_prices(db, uid, [project.id])  # their own prices in this project
    for uid in wanted - current:
        db.add(ProjectMember(project_id=project.id, user_id=uid))
    added = wanted - current - {user.id}
    notify(db, added, "project_assigned", org_id=org.id, org=org.name, project_id=project.id, project=project.name)
    db.commit()
    return {"member_ids": sorted(wanted)}


PAGE_SIZES = (10, 25, 50, 100)
ARCHIVE_MAX = 500


def _firm_reports_query(db: Session, projects: dict[int, Project], status: str | None = None,
                        project_id: int | None = None, user_id: int | None = None,
                        year: int | None = None, week: int | None = None):
    """The firm's reports (on its projects, no drafts), filtered like the Raportit list."""
    q = db.query(WeeklyReport).filter(
        WeeklyReport.project_id.in_(list(projects) or [-1]), WeeklyReport.review_status.isnot(None)
    )
    if status:
        q = q.filter(WeeklyReport.review_status == status)
    if project_id:
        q = q.filter(WeeklyReport.project_id == project_id)
    if user_id:
        q = q.filter(WeeklyReport.user_id == user_id)
    if year:
        q = q.filter(WeeklyReport.year == year)
    if week:
        q = q.filter(WeeklyReport.week_number == week)
    return q


def _ordered(q):
    return q.order_by(
        (WeeklyReport.review_status != "submitted"),
        WeeklyReport.year.desc(), WeeklyReport.week_number.desc(), WeeklyReport.id.desc(),
    )


@router.get("/{org_id}/reports")
def firm_reports(
    org_id: int, status: str | None = None, project_id: int | None = None, user_id: int | None = None,
    year: int | None = None, week: int | None = None, page: int = 1, size: int = 25,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    org, _ = require_member(db, user, org_id, MANAGE)
    projects = {p.id: p for p in db.query(Project).filter(Project.org_id == org.id)}
    q = _firm_reports_query(db, projects, status, project_id, user_id, year, week)
    size = size if size in PAGE_SIZES else 25
    total = q.count()
    page = max(1, page)
    rows = _ordered(q).offset((page - 1) * size).limit(size).all()
    return {"total": total, "page": page, "page_size": size, "items": [_report_row(db, r, projects) for r in rows]}


@router.get("/{org_id}/reports/archive")
def firm_reports_archive(
    org_id: int, ids: str | None = None, all: bool = False, prices: bool = True,
    status: str | None = None, project_id: int | None = None, user_id: int | None = None,
    year: int | None = None, week: int | None = None,
    db: Session = Depends(get_db), user: User = Depends(get_download_user),
):
    """The chosen reports (ids, or all matching the list's filter) as one ZIP: a PDF per
    report and yhteenveto.csv for payroll."""
    from fastapi.responses import Response

    from app.services.report_archive import build_archive, safe_name

    org, _ = require_member(db, user, org_id, MANAGE)
    projects = {p.id: p for p in db.query(Project).filter(Project.org_id == org.id)}
    if all:
        q = _firm_reports_query(db, projects, status, project_id, user_id, year, week)
    else:
        try:
            wanted = {int(x) for x in (ids or "").split(",") if x.strip()}
        except ValueError:
            raise HTTPException(status_code=422, detail="Bad report ids")
        q = _firm_reports_query(db, projects).filter(WeeklyReport.id.in_(wanted or [-1]))
    if q.count() > ARCHIVE_MAX:
        raise HTTPException(status_code=413, detail=f"At most {ARCHIVE_MAX} reports at a time")
    reports = _ordered(q).all()
    if not reports:
        raise HTTPException(status_code=404, detail="No reports")
    rows = []
    for r in reports:
        p = projects.get(r.project_id)
        hours, area = _totals(r)
        rows.append({
            "report": r, "worker": _worker(db, r)["name"], "project": p.name if p else "",
            "hours": hours, "area": area,
            "overtime": round(sum(_num(e.hours) for e in r.entries if e.overtime), 2),
            "amount": report_amount(r, rated_project(db, p, r.user_id)) if prices else None,
            "pdf": _report_pdf_bytes(db, r, prices),
        })
    data = build_archive(rows, priced=prices)
    name = f"{safe_name(org.name) or 'raportit'}_raportit_{utcnow().date().isoformat()}.zip"
    return Response(data, media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.get("/{org_id}/reports/{report_id}")
def firm_report(org_id: int, report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_member(db, user, org_id, MANAGE)
    report, project = _firm_report(db, org_id, report_id)
    return _report_detail(db, report, project)


@router.get("/{org_id}/reports/{report_id}/pdf")
def firm_report_pdf(org_id: int, report_id: int, prices: bool = True, db: Session = Depends(get_db), user: User = Depends(get_download_user)):
    require_member(db, user, org_id, MANAGE)
    report, _ = _firm_report(db, org_id, report_id)
    return _pdf_response(db, report, priced=prices)


@router.post("/{org_id}/reports/{report_id}/approve")
def approve_report(org_id: int, report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org, _ = require_member(db, user, org_id, MANAGE)
    report, project = _firm_report(db, org_id, report_id)
    if report.review_status != "submitted":
        raise HTTPException(status_code=409, detail="Report is not waiting for approval")
    report.review_status, report.reviewed_by, report.reviewed_at = "approved", user.id, utcnow()
    report.review_comment = None
    notify(db, [report.user_id], "report_approved", org=org.name, report_id=report.id,
           project=project.name, week=report.week_number, year=report.year)
    db.commit()
    return _report_detail(db, report, project)


@router.post("/{org_id}/reports/{report_id}/return")
def return_report(
    org_id: int, report_id: int, payload: CommentIn,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    org, _ = require_member(db, user, org_id, MANAGE)
    report, project = _firm_report(db, org_id, report_id)
    if report.review_status not in ("submitted", "approved") or report.contractor_status in ("forwarded", "accepted"):
        raise HTTPException(status_code=409, detail="Report can't be returned now")
    if report.user_id is None:
        raise HTTPException(status_code=409, detail="The author's account was deleted")
    report.review_status, report.reviewed_by, report.reviewed_at = "returned", user.id, utcnow()
    report.review_comment = (payload.comment or "").strip() or None
    notify(db, [report.user_id], "report_returned", org=org.name, report_id=report.id,
           project=project.name, week=report.week_number, year=report.year)
    db.commit()
    return _report_detail(db, report, project)


def _week_rows(db: Session, report_q, label) -> list[dict]:
    groups: dict[tuple, dict] = {}
    for r in report_q:
        key = (label(r), _worker(db, r)["name"])
        g = groups.setdefault(key, {"project": key[0], "worker": key[1], "hours": 0.0, "area": 0.0, "reports": 0})
        h, a = _totals(r)
        g["hours"] = round(g["hours"] + h, 2)
        g["area"] = round(g["area"] + a, 2)
        g["reports"] += 1
    return sorted(groups.values(), key=lambda g: (g["project"].lower(), g["worker"].lower()))


@router.get("/{org_id}/summary")
def firm_summary(
    org_id: int, year: int, week: int, format: str = "json",
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    """Approved hours and m² for one week, per project and worker."""
    org, _ = require_member(db, user, org_id, MANAGE)
    projects = {p.id: p for p in db.query(Project).filter(Project.org_id == org.id)}
    reports = db.query(WeeklyReport).filter(
        WeeklyReport.project_id.in_(list(projects) or [-1]), WeeklyReport.review_status == "approved",
        WeeklyReport.year == year, WeeklyReport.week_number == week,
    ).all()
    rows = _week_rows(db, reports, lambda r: projects[r.project_id].name)
    if format == "csv":
        import csv
        import io

        from fastapi.responses import Response

        buf = io.StringIO()
        w = csv.writer(buf, delimiter=";")
        w.writerow(["Projekti", "Tekijä", "Tunnit", "m2", "Raportit"])
        for g in rows:
            w.writerow([g["project"], g["worker"], str(g["hours"]).replace(".", ","),
                        str(g["area"]).replace(".", ","), g["reports"]])
        return Response("﻿" + buf.getvalue(), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="viikko-{week}-{year}.csv"'})
    return {"year": year, "week": week, "rows": rows,
            "hours": round(sum(g["hours"] for g in rows), 2), "area": round(sum(g["area"] for g in rows), 2)}


@router.get("/{org_id}/overview")
def firm_overview(org_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org, m = require_member(db, user, org_id, MANAGE)
    project_ids = [pid for (pid,) in db.query(Project.id).filter(Project.org_id == org.id)]
    waiting = (
        db.query(func.count(WeeklyReport.id))
        .filter(WeeklyReport.project_id.in_(project_ids or [-1]), WeeklyReport.review_status == "submitted")
        .scalar()
    )
    pending = (
        db.query(func.count(OrgMember.id)).filter(OrgMember.org_id == org.id, OrgMember.status == "pending").scalar()
    )
    site_invites = (
        db.query(func.count(SiteLink.id)).filter(SiteLink.sub_org_id == org.id, SiteLink.status == "invited").scalar()
    )
    incoming = _incoming_query(db, org.id).filter(WeeklyReport.contractor_status == "forwarded").count()
    return {
        "firm": _firm_out(db, org, m), "waiting": waiting, "join_requests": pending,
        "site_invites": site_invites, "incoming": incoming, "projects": len(project_ids),
    }


# ═══ Phase 3: shared sites with subcontractor firms ═════════════════════

class SubInviteIn(BaseModel):
    business_id: str

    @field_validator("business_id")
    @classmethod
    def _bid(cls, v):
        v = v.strip()
        if not valid_business_id(v):
            raise ValueError("Invalid business ID")
        return v


def _child_project_ids(db: Session, org_id: int) -> list[int]:
    """Subcontractors' projects linked to this firm's sites (any state but invited/declined)."""
    return [
        cid
        for (cid,) in db.query(SiteLink.child_project_id)
        .join(Project, Project.id == SiteLink.parent_project_id)
        .filter(Project.org_id == org_id, SiteLink.child_project_id.isnot(None),
                SiteLink.status.in_(("active", "ended")))
    ]


def _incoming_query(db: Session, org_id: int):
    return db.query(WeeklyReport).filter(
        WeeklyReport.project_id.in_(_child_project_ids(db, org_id) or [-1]),
        WeeklyReport.contractor_status.isnot(None),
    )


def _link_for_sub(db: Session, org_id: int, link_id: int) -> SiteLink:
    link = db.query(SiteLink).filter(SiteLink.id == link_id, SiteLink.sub_org_id == org_id).first()
    if not link:
        raise HTTPException(status_code=404, detail="Site not found")
    return link


@router.get("/{org_id}/sites")
def sites(org_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org, _ = require_member(db, user, org_id, MANAGE)
    as_main = []
    for p in db.query(Project).filter(Project.org_id == org.id).order_by(Project.name):
        links = db.query(SiteLink).filter(SiteLink.parent_project_id == p.id, SiteLink.status != "declined").all()
        if not links:
            continue
        subs = []
        for link in links:
            sub = db.get(Organization, link.sub_org_id)
            waiting = 0
            if link.child_project_id:
                waiting = db.query(func.count(WeeklyReport.id)).filter(
                    WeeklyReport.project_id == link.child_project_id, WeeklyReport.contractor_status == "forwarded"
                ).scalar()
            subs.append({"link_id": link.id, "status": link.status, "waiting": waiting,
                         "org": {"name": sub.name, "business_id": sub.business_id} if sub else None})
        as_main.append({"project": {"id": p.id, "name": p.name, "address": p.address}, "subs": subs})
    as_sub = []
    for link in db.query(SiteLink).filter(SiteLink.sub_org_id == org.id, SiteLink.status != "declined").order_by(
        SiteLink.created_at.desc()
    ):
        parent = db.get(Project, link.parent_project_id)
        main = db.get(Organization, parent.org_id) if parent else None
        as_sub.append({
            "link_id": link.id, "status": link.status, "child_project_id": link.child_project_id,
            "main_org": {"name": main.name, "business_id": main.business_id} if main else None,
            "project": {"name": parent.name, "address": parent.address} if parent else None,
        })
    return {"as_main": as_main, "as_sub": as_sub}


@router.post("/{org_id}/projects/{project_id}/subcontractors", status_code=201)
def invite_subcontractor(
    org_id: int, project_id: int, payload: SubInviteIn, request: Request,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    org, _ = require_member(db, user, org_id, MANAGE)
    project = db.query(Project).filter(Project.id == project_id, Project.org_id == org.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    sub = db.query(Organization).filter(Organization.business_id == payload.business_id).first()
    if not sub:
        raise HTTPException(status_code=404, detail="No firm with that business ID")
    if sub.id == org.id:
        raise HTTPException(status_code=400, detail="That is your own firm")
    if db.query(SiteLink.id).filter(SiteLink.parent_project_id == project.id, SiteLink.sub_org_id == sub.id,
                                    SiteLink.status.in_(("invited", "active"))).first():
        raise HTTPException(status_code=409, detail="Already invited")
    link = SiteLink(parent_project_id=project.id, sub_org_id=sub.id, created_by=user.id)
    db.add(link)
    db.flush()
    notify(db, manager_ids(db, sub.id), "site_invite", org_id=sub.id, org=sub.name, main=org.name,
           project=project.name, link_id=link.id)
    audit.log(db, "site_invite", actor_id=user.id, details={"firm": org.name, "sub": sub.name,
                                                           "project": project.name}, request=request)
    db.commit()
    return {"link_id": link.id, "status": link.status, "org": {"name": sub.name, "business_id": sub.business_id}}


@router.post("/{org_id}/sites/{link_id}/accept")
def accept_site(org_id: int, link_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org, _ = require_member(db, user, org_id, MANAGE)
    link = _link_for_sub(db, org.id, link_id)
    if link.status != "invited":
        raise HTTPException(status_code=409, detail="Invite is no longer open")
    parent = db.get(Project, link.parent_project_id)
    main = db.get(Organization, parent.org_id)
    child = Project(
        user_id=user.id, org_id=org.id, parent_project_id=parent.id, project_code=parent.project_code,
        name=parent.name, address=parent.address, general_company=main_contractor_name(main.name),
    )
    db.add(child)
    db.flush()
    link.child_project_id, link.status = child.id, "active"
    notify(db, manager_ids(db, main.id), "site_accepted", org_id=main.id, org=main.name, sub=org.name,
           project=parent.name)
    db.commit()
    return {"link_id": link.id, "status": link.status, "child_project_id": child.id}


@router.post("/{org_id}/sites/{link_id}/decline", status_code=204)
def decline_site(org_id: int, link_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org, _ = require_member(db, user, org_id, MANAGE)
    link = _link_for_sub(db, org.id, link_id)
    if link.status != "invited":
        raise HTTPException(status_code=409, detail="Invite is no longer open")
    link.status = "declined"
    db.commit()


@router.post("/{org_id}/sites/{link_id}/end", status_code=204)
def end_site(org_id: int, link_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Either side ends the cooperation; history stays visible to both."""
    org, _ = require_member(db, user, org_id, MANAGE)
    link = db.get(SiteLink, link_id)
    parent = db.get(Project, link.parent_project_id) if link else None
    if not link or (link.sub_org_id != org.id and (not parent or parent.org_id != org.id)):
        raise HTTPException(status_code=404, detail="Site not found")
    link.status = "ended" if link.child_project_id else "declined"
    db.commit()


@router.post("/{org_id}/reports/{report_id}/forward")
def forward_report(org_id: int, report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org, _ = require_member(db, user, org_id, MANAGE)
    report, project = _firm_report(db, org.id, report_id)
    link = (
        db.query(SiteLink)
        .filter(SiteLink.child_project_id == project.id, SiteLink.sub_org_id == org.id, SiteLink.status == "active")
        .first()
    )
    if not link:
        raise HTTPException(status_code=400, detail="This project is not a shared site")
    if report.review_status != "approved":
        raise HTTPException(status_code=409, detail="Approve the report first")
    if report.contractor_status in ("forwarded", "accepted"):
        raise HTTPException(status_code=409, detail="Already forwarded")
    report.contractor_status, report.forwarded_at, report.contractor_comment = "forwarded", utcnow(), None
    parent = db.get(Project, link.parent_project_id)
    notify(db, manager_ids(db, parent.org_id), "report_forwarded", org_id=parent.org_id, sub=org.name,
           project=parent.name, report_id=report.id, week=report.week_number, year=report.year)
    db.commit()
    return _report_detail(db, report, project)


def _incoming_report(db: Session, org_id: int, report_id: int) -> tuple[WeeklyReport, Project]:
    report = _incoming_query(db, org_id).filter(WeeklyReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report, db.get(Project, report.project_id)


@router.get("/{org_id}/incoming")
def incoming(
    org_id: int, status: str | None = None, page: int = 1,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    org, _ = require_member(db, user, org_id, MANAGE)
    q = _incoming_query(db, org.id)
    if status:
        q = q.filter(WeeklyReport.contractor_status == status)
    total = q.count()
    page = max(1, page)
    rows = (
        q.order_by((WeeklyReport.contractor_status != "forwarded"), WeeklyReport.year.desc(),
                   WeeklyReport.week_number.desc(), WeeklyReport.id.desc())
        .offset((page - 1) * 25).limit(25).all()
    )
    items = []
    for r in rows:
        child = db.get(Project, r.project_id)
        sub = db.get(Organization, child.org_id)
        parent = db.get(Project, child.parent_project_id) if child.parent_project_id else None
        row = _report_row(db, r, {child.id: parent or child}, priced=False)
        row["sub"] = {"name": sub.name} if sub else None
        items.append(row)
    return {"total": total, "page": page, "page_size": 25, "items": items}


@router.get("/{org_id}/incoming/{report_id}")
def incoming_detail(org_id: int, report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_member(db, user, org_id, MANAGE)
    report, child = _incoming_report(db, org_id, report_id)
    data = _report_detail(db, report, child, priced=False)
    sub = db.get(Organization, child.org_id)
    data["sub"] = {"name": sub.name, "business_id": sub.business_id} if sub else None
    return data


@router.get("/{org_id}/incoming/{report_id}/pdf")
def incoming_pdf(org_id: int, report_id: int, db: Session = Depends(get_db), user: User = Depends(get_download_user)):
    require_member(db, user, org_id, MANAGE)
    report, _ = _incoming_report(db, org_id, report_id)
    return _pdf_response(db, report, priced=False)


def _contractor_review(db: Session, org: Organization, report: WeeklyReport, child: Project,
                       status: str, comment: str | None) -> dict:
    if report.contractor_status != "forwarded":
        raise HTTPException(status_code=409, detail="Report is not waiting for review")
    report.contractor_status = status
    report.contractor_comment = (comment or "").strip() or None if status == "returned" else None
    notify(db, manager_ids(db, child.org_id), f"contractor_{status}", org_id=child.org_id, main=org.name,
           project=child.name, report_id=report.id, week=report.week_number, year=report.year)
    db.commit()
    return _report_detail(db, report, child, priced=False)


@router.post("/{org_id}/incoming/{report_id}/accept")
def incoming_accept(org_id: int, report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    org, _ = require_member(db, user, org_id, MANAGE)
    report, child = _incoming_report(db, org.id, report_id)
    return _contractor_review(db, org, report, child, "accepted", None)


@router.post("/{org_id}/incoming/{report_id}/return")
def incoming_return(
    org_id: int, report_id: int, payload: CommentIn,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    org, _ = require_member(db, user, org_id, MANAGE)
    report, child = _incoming_report(db, org.id, report_id)
    return _contractor_review(db, org, report, child, "returned", payload.comment)
