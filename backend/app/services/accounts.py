"""Account-wide operations shared by the user's own settings and the admin area."""
from datetime import date, datetime, timezone

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.admin import AuditLog, PasswordReset
from app.models.avatar import Avatar
from app.models.firm import Notification, OrgInvite, OrgMember, Organization, ProjectMember
from app.models.price_item import PriceOverride
from app.models.project import Project
from app.models.time_entry import PushSubscription, TimeEntry, TimerReminder
from app.models.support import SupportAttachment, SupportMessage, SupportTicket
from app.models.user import User
from app.models.weekly_report import WeeklyReport
from app.models.work_code import WorkCode
from app.models.work_entry import WorkEntry
from app.schemas.project import ProjectOut
from app.schemas.report import ReportOut
from app.schemas.user import UserOut
from app.schemas.work_code import WorkCodeOut
from app.services.pricing import delete_price_items


def utcnow() -> datetime:
    """Naive UTC, matching how DateTime columns are stored."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def build_export(db: Session, user: User) -> dict:
    """Everything stored about the user (GDPR art. 15/20), ready for JSON."""
    projects = db.query(Project).filter(Project.user_id == user.id).all()
    reports = db.query(WeeklyReport).filter(WeeklyReport.user_id == user.id).all()
    codes = db.query(WorkCode).filter(WorkCode.user_id == user.id).all()
    data = {
        "exported_at": date.today().isoformat(),
        "user": UserOut.model_validate(user).model_dump(),
        "projects": [ProjectOut.model_validate(p).model_dump() for p in projects],
        "reports": [ReportOut.model_validate(r).model_dump() for r in reports],
        "work_codes": [WorkCodeOut.model_validate(c).model_dump() for c in codes],
        "firms": [
            {"firm": org.name, "business_id": org.business_id, "role": m.role, "status": m.status,
             "joined_at": m.joined_at}
            for m, org in db.query(OrgMember, Organization)
            .join(Organization, Organization.id == OrgMember.org_id)
            .filter(OrgMember.user_id == user.id)
        ],
        # Timer runs, with the location saved at Start / Stop
        "time_entries": [
            {c: getattr(t, c) for c in ("project_id", "status", "started_at", "stopped_at", "break_seconds", "tz",
                                        "task_kind", "description", "hours", "start_lat", "start_lng",
                                        "stop_lat", "stop_lng")}
            for t in db.query(TimeEntry).filter(TimeEntry.user_id == user.id).order_by(TimeEntry.id)
        ],
    }
    return jsonable_encoder(data)


def export_filename() -> str:
    return f"donego-export-{date.today().isoformat()}.json"


def delete_tickets(db: Session, ticket_ids: list[int]) -> None:
    """Delete support tickets with their messages and screenshots (no commit)."""
    if not ticket_ids:
        return
    msg_ids = [m for (m,) in db.query(SupportMessage.id).filter(SupportMessage.ticket_id.in_(ticket_ids))]
    if msg_ids:
        db.query(SupportAttachment).filter(SupportAttachment.message_id.in_(msg_ids)).delete(
            synchronize_session=False
        )
    db.query(SupportMessage).filter(SupportMessage.ticket_id.in_(ticket_ids)).delete(
        synchronize_session=False
    )
    db.query(SupportTicket).filter(SupportTicket.id.in_(ticket_ids)).delete(synchronize_session=False)


def delete_user(db: Session, user: User, *, delete_firms: bool = False) -> None:
    """Permanently delete the account and everything that belongs to it (no commit).

    A firm owner must hand the firm over or delete it first; the platform admin may
    delete the firm together with the account (delete_firms=True). Approved firm
    reports stay with the firm as payroll / billing records, without the author link.
    """
    uid = user.id
    owned = db.query(Organization).filter(Organization.owner_id == uid).all()
    if owned and not delete_firms:
        raise HTTPException(status_code=409, detail="Transfer or delete your firm first")
    if owned:
        from app.routers.firms import delete_firm
        for org in owned:
            delete_firm(db, org)
        db.flush()

    # Firm projects this person created stay with the firm (owner takes them over)
    for project in db.query(Project).filter(Project.user_id == uid, Project.org_id.isnot(None)):
        org = db.get(Organization, project.org_id)
        project.user_id = org.owner_id
    db.query(ProjectMember).filter(ProjectMember.user_id == uid).delete(synchronize_session=False)
    db.query(PriceOverride).filter(PriceOverride.user_id == uid).delete(synchronize_session=False)
    db.query(OrgMember).filter(OrgMember.user_id == uid).delete(synchronize_session=False)
    db.query(OrgInvite).filter(OrgInvite.email == user.email.lower()).delete(synchronize_session=False)
    db.query(Notification).filter(Notification.user_id == uid).delete(synchronize_session=False)
    for model in (TimeEntry, TimerReminder, PushSubscription):
        db.query(model).filter(model.user_id == uid).delete(synchronize_session=False)
    kept = db.query(WeeklyReport).filter(
        WeeklyReport.user_id == uid,
        or_(WeeklyReport.review_status == "approved", WeeklyReport.contractor_status.isnot(None)),
    )
    kept.update(
        {WeeklyReport.user_id: None, WeeklyReport.worker_name: f"{user.name} {user.surname}".strip()},
        synchronize_session=False,
    )
    delete_tickets(db, [t for (t,) in db.query(SupportTicket.id).filter(SupportTicket.user_id == uid)])
    # Replies this person wrote in other people's tickets (as an admin) stay, unsigned
    db.query(SupportMessage).filter(SupportMessage.author_id == uid).update(
        {SupportMessage.author_id: None}, synchronize_session=False
    )
    report_ids = [r.id for r in db.query(WeeklyReport.id).filter(WeeklyReport.user_id == uid)]
    if report_ids:
        db.query(WorkEntry).filter(WorkEntry.report_id.in_(report_ids)).delete(
            synchronize_session=False
        )
    db.query(WeeklyReport).filter(WeeklyReport.user_id == uid).delete(synchronize_session=False)
    delete_price_items(db, [pid for (pid,) in db.query(Project.id).filter(Project.user_id == uid)])
    db.query(Project).filter(Project.user_id == uid).delete(synchronize_session=False)
    db.query(WorkCode).filter(WorkCode.user_id == uid).delete(synchronize_session=False)
    db.query(Avatar).filter(Avatar.user_id == uid).delete(synchronize_session=False)
    db.query(PasswordReset).filter(PasswordReset.user_id == uid).delete(synchronize_session=False)
    # Keep the audit trail but drop the link to the removed person
    db.query(AuditLog).filter(AuditLog.target_user_id == uid).update(
        {AuditLog.target_user_id: None}, synchronize_session=False
    )
    db.query(AuditLog).filter(AuditLog.actor_id == uid).update(
        {AuditLog.actor_id: None}, synchronize_session=False
    )
    db.query(User).filter(User.id == uid).delete(synchronize_session=False)
