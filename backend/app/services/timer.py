"""The timer (Ajastin): tracked time -> a row in the week report of the start day."""
import math
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.firm import Organization
from app.models.price_item import PriceItem
from app.models.project import Project
from app.models.time_entry import TimeEntry
from app.models.user import User
from app.models.weekly_report import WeeklyReport
from app.models.work_code import WorkCode
from app.models.work_entry import WorkEntry
from app.schemas.report import WorkEntryIn
from app.services import app_settings
from app.services.access import can_report_on
from app.services.hours import MAX_HOURS, normalize_hours
from app.services.pricing import effective_items, priced_fields, rated_project
from app.services.report_columns import resolve_columns

DAYS = ["Ma", "Ti", "Ke", "To", "Pe", "La", "Su"]
ROUND_STEPS = (0, 5, 15, 30)
OPEN = ("running", "paused")
LOCKED = ("submitted", "approved")
DEFAULT_TZ = "Europe/Helsinki"


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def to_utc(value: datetime) -> datetime:
    """A client time (aware, or naive = UTC) as the app's naive UTC."""
    return value.astimezone(timezone.utc).replace(tzinfo=None) if value.tzinfo else value


def zone(name: str | None) -> ZoneInfo:
    try:
        return ZoneInfo(name or DEFAULT_TZ)
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo(DEFAULT_TZ)


def valid_tz(name: str) -> bool:
    try:
        ZoneInfo(name)
        return True
    except (ZoneInfoNotFoundError, ValueError):
        return False


def enabled(db: Session) -> bool:
    return bool(app_settings.get(db, "time_tracking_enabled"))


def firm_allows(db: Session, project: Project) -> bool:
    if project.org_id is None:
        return True
    org = db.get(Organization, project.org_id)
    return bool(org and org.timer_enabled)


def can_start(db: Session, user: User, project: Project | None) -> bool:
    return enabled(db) and can_report_on(db, user, project) and firm_allows(db, project)


def open_entry(db: Session, user_id: int) -> TimeEntry | None:
    return (db.query(TimeEntry).filter(TimeEntry.user_id == user_id, TimeEntry.status.in_(OPEN))
            .order_by(TimeEntry.id.desc()).first())


def break_seconds(entry: TimeEntry, at: datetime) -> int:
    """Breaks up to `at`, the current one included."""
    extra = max(0, (at - entry.paused_at).total_seconds()) if entry.paused_at else 0
    return int(entry.break_seconds or 0) + int(extra)


def worked_seconds(entry: TimeEntry, at: datetime) -> int:
    return max(0, int((at - entry.started_at).total_seconds()) - break_seconds(entry, at))


def rounded_minutes(seconds: int, step: int, mode: str | None) -> int:
    """Whole minutes, then to the project's step: nearest (default) or up."""
    minutes = seconds / 60
    if not step:
        return round(minutes)
    if mode == "up":
        return math.ceil(minutes / step - 1e-9) * step
    return int(math.floor(minutes / step + 0.5)) * step


def booked_hours(entry: TimeEntry, project, at: datetime) -> float:
    step = getattr(project, "timer_round", 0) or 0
    return rounded_minutes(worked_seconds(entry, at), step, getattr(project, "timer_round_mode", None)) / 60


def start_day(entry: TimeEntry) -> tuple[int, int, str]:
    """(ISO year, week, day code) of the start in the worker's own zone."""
    local = entry.started_at.replace(tzinfo=timezone.utc).astimezone(zone(entry.tz))
    year, week, weekday = local.isocalendar()
    return year, week, DAYS[weekday - 1]


def local_now(tz: str | None, at: datetime | None = None) -> datetime:
    return (at or utcnow()).replace(tzinfo=timezone.utc).astimezone(zone(tz))


def check_task(db: Session, user: User, project: Project, kind: str, price_item_id, work_code, description) -> dict:
    """The task fields of a run, checked: an hourly item of the worker's list, one of
    their work codes, or a description."""
    if kind == "item":
        items = effective_items(db, project, user.id)
        item = items.get(price_item_id)
        if item is None or item.kind != "hourly":
            raise HTTPException(status_code=422, detail="Choose an hourly item of the project")
        return {"task_kind": "item", "price_item_id": item.id, "work_code": None, "description": None}
    if kind == "code":
        ok = work_code is not None and db.query(WorkCode.id).filter(
            WorkCode.user_id == user.id, WorkCode.code == work_code).first()
        if not ok:
            raise HTTPException(status_code=422, detail="Unknown work code")
        return {"task_kind": "code", "price_item_id": None, "work_code": work_code, "description": None}
    if kind == "own":
        text = " ".join((description or "").split())[:300]
        return {"task_kind": "own", "price_item_id": None, "work_code": None, "description": text or None}
    return {"task_kind": "none", "price_item_id": None, "work_code": None, "description": None}


def book(db: Session, entry: TimeEntry, project: Project, at: datetime) -> WeeklyReport:
    """Add the run to the author's week report of its start day (no commit).

    The newest report of that project and week that can still be edited takes it; a
    submitted or approved week gets a new draft, so tracked time is never lost.
    """
    hours = booked_hours(entry, project, at)
    if hours <= 0:
        raise HTTPException(status_code=422, detail="No time to book")
    if hours > MAX_HOURS:
        raise HTTPException(status_code=422, detail="Over 24 hours: set the stop time")
    year, week, day = start_day(entry)
    report = (db.query(WeeklyReport)
              .filter(WeeklyReport.user_id == entry.user_id, WeeklyReport.project_id == project.id,
                      WeeklyReport.year == year, WeeklyReport.week_number == week,
                      (WeeklyReport.review_status.is_(None)) | (WeeklyReport.review_status.notin_(LOCKED)))
              .order_by(WeeklyReport.id.desc()).first())
    if report is None:
        report = WeeklyReport(user_id=entry.user_id, project_id=project.id, year=year, week_number=week,
                              status="draft")
        db.add(report)
        db.flush()
    else:
        # The timer's row needs the hours column (and the item column for a task)
        cols = resolve_columns(report.columns, report.entries)
        need = ["hours"] + (["item"] if entry.task_kind != "none" else [])
        if any(c not in cols for c in need):
            report.columns = ",".join(c for c in ("hours", "overtime", "item") if c in cols or c in need)

    row = WorkEntryIn(day=day, hours=normalize_hours(f"{hours:.4f}"), price_item_id=entry.price_item_id,
                      work_code=entry.work_code, description=entry.description)
    rated = rated_project(db, project, entry.user_id)
    items = effective_items(db, project, entry.user_id)
    db.add(WorkEntry(report_id=report.id, day=row.day, hours=row.hours, description=row.description,
                     work_code=row.work_code, time_entry_id=entry.id, **priced_fields(row, rated, items)))
    entry.hours = row.hours
    entry.report_id = report.id
    return report


def entry_out(db: Session, entry: TimeEntry | None) -> dict | None:
    if entry is None:
        return None
    project = db.get(Project, entry.project_id) if entry.project_id else None
    now = utcnow()
    return {
        "id": entry.id,
        "project_id": entry.project_id,
        "project_name": project.name if project else None,
        "status": entry.status,
        "started_at": entry.started_at.isoformat() + "Z",
        "paused_at": entry.paused_at.isoformat() + "Z" if entry.paused_at else None,
        "break_seconds": break_seconds(entry, now),
        "worked_seconds": worked_seconds(entry, now),
        "tz": entry.tz,
        "task_kind": entry.task_kind,
        "price_item_id": entry.price_item_id,
        "item_name": (db.get(PriceItem, entry.price_item_id).name
                      if entry.price_item_id and db.get(PriceItem, entry.price_item_id) else None),
        "work_code": entry.work_code,
        "description": entry.description,
        "server_now": now.isoformat() + "Z",
    }


def settings_out(project: Project) -> dict:
    return {
        "timer_round": project.timer_round or 0,
        "timer_round_mode": project.timer_round_mode or "nearest",
        "timer_gps": bool(project.timer_gps),
        "remind_start": project.remind_start,
        "remind_stop": project.remind_stop,
        "remind_days": [int(d) for d in (project.remind_days or "1,2,3,4,5").split(",") if d],
    }


def stop_bounds(entry: TimeEntry, stopped_at: datetime | None) -> datetime:
    now = utcnow()
    at = to_utc(stopped_at) if stopped_at else now
    if at > now + timedelta(minutes=1):
        raise HTTPException(status_code=422, detail="The stop time is in the future")
    if at < entry.started_at:
        raise HTTPException(status_code=422, detail="The stop time is before the start")
    return min(at, now)
