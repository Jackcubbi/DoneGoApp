"""The timer (Ajastin): Start / pause / Stop on a project; Stop books the time into the
week report of the start day."""
import re
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.firm import Organization
from app.models.project import Project
from app.models.time_entry import TimeEntry
from app.models.user import User
from app.services import timer as svc
from app.services.access import can_manage_project, paused_org_ids, reportable_project_ids

router = APIRouter(prefix="/api/timer", tags=["timer"])

TaskKind = Literal["item", "code", "own", "none"]
_HHMM = re.compile(r"([01]\d|2[0-3]):[0-5]\d")


class Where(BaseModel):
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    acc: float | None = Field(default=None, ge=0, le=100000)


class TaskIn(BaseModel):
    task_kind: TaskKind = "none"
    price_item_id: int | None = None
    work_code: int | None = None
    description: str | None = Field(default=None, max_length=300)


class StartIn(TaskIn, Where):
    project_id: int
    tz: str = Field(default=svc.DEFAULT_TZ, max_length=60)


class StopIn(Where):
    stopped_at: datetime | None = None  # moved earlier in the confirm step
    task: TaskIn | None = None


class SettingsIn(BaseModel):
    timer_round: Literal[0, 5, 15, 30] = 0
    timer_round_mode: Literal["nearest", "up"] = "nearest"
    timer_gps: bool = False
    remind_start: str | None = None
    remind_stop: str | None = None
    remind_days: list[int] = Field(default=[1, 2, 3, 4, 5], max_length=7)

    @field_validator("remind_start", "remind_stop", mode="before")
    @classmethod
    def _time(cls, v):
        if v in (None, ""):
            return None
        if not isinstance(v, str) or not _HHMM.fullmatch(v):
            raise ValueError("time must be HH:MM")
        return v

    @field_validator("remind_days")
    @classmethod
    def _days(cls, v):
        if any(d < 1 or d > 7 for d in v):
            raise ValueError("days are 1 (Mon) to 7 (Sun)")
        return sorted(set(v))


def _project(db: Session, user: User, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if not project or not svc.can_report_on(db, user, project):
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def _open(db: Session, user: User) -> TimeEntry:
    entry = svc.open_entry(db, user.id)
    if entry is None:
        raise HTTPException(status_code=409, detail="No timer running")
    return entry


def _allowed_projects(db: Session, user: User) -> list[Project]:
    firm_ids = reportable_project_ids(db, user)
    rows = (db.query(Project)
            .filter(((Project.user_id == user.id) & Project.org_id.is_(None)) | Project.id.in_(firm_ids or [-1]))
            .order_by(Project.created_at.desc()).all())
    off = {oid for (oid,) in db.query(Organization.id).filter(Organization.timer_enabled.is_(False))}
    off |= paused_org_ids(db)
    return [p for p in rows if p.org_id is None or p.org_id not in off]


@router.get("")
def get_timer(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The open run (if any) and the projects the timer can start on."""
    enabled = svc.enabled(db)
    projects = _allowed_projects(db, user) if enabled else []
    return {
        "enabled": enabled,
        "entry": svc.entry_out(db, svc.open_entry(db, user.id)),
        "projects": [{"id": p.id, "name": p.name, "org_id": p.org_id, **svc.settings_out(p)} for p in projects],
    }


@router.post("/start")
def start(payload: StartIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = _project(db, user, payload.project_id)
    if not svc.can_start(db, user, project):
        raise HTTPException(status_code=403, detail="The timer is switched off")
    if svc.open_entry(db, user.id):
        raise HTTPException(status_code=409, detail="A timer is already running")
    if not svc.valid_tz(payload.tz):
        raise HTTPException(status_code=422, detail="Unknown time zone")
    task = svc.check_task(db, user, project, payload.task_kind, payload.price_item_id, payload.work_code,
                          payload.description)
    gps = project.timer_gps and payload.lat is not None and payload.lng is not None
    entry = TimeEntry(user_id=user.id, project_id=project.id, status="running", started_at=svc.utcnow(),
                      tz=payload.tz, break_seconds=0, **task,
                      start_lat=payload.lat if gps else None, start_lng=payload.lng if gps else None,
                      start_acc=payload.acc if gps else None)
    db.add(entry)
    db.commit()
    return svc.entry_out(db, entry)


@router.put("/task")
def set_task(payload: TaskIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    entry = _open(db, user)
    project = _project(db, user, entry.project_id)
    for k, v in svc.check_task(db, user, project, payload.task_kind, payload.price_item_id, payload.work_code,
                               payload.description).items():
        setattr(entry, k, v)
    db.commit()
    return svc.entry_out(db, entry)


@router.post("/pause")
def pause(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    entry = _open(db, user)
    if entry.status != "running":
        raise HTTPException(status_code=409, detail="Already on a break")
    entry.status, entry.paused_at = "paused", svc.utcnow()
    db.commit()
    return svc.entry_out(db, entry)


@router.post("/resume")
def resume(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    entry = _open(db, user)
    if entry.status != "paused":
        raise HTTPException(status_code=409, detail="Not on a break")
    entry.break_seconds = svc.break_seconds(entry, svc.utcnow())
    entry.status, entry.paused_at = "running", None
    db.commit()
    return svc.entry_out(db, entry)


@router.post("/stop")
def stop(payload: StopIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Stop and book: a stopped run always books, even if the firm switched the timer
    off meanwhile (only new starts are refused)."""
    entry = _open(db, user)
    project = _project(db, user, entry.project_id)
    at = svc.stop_bounds(entry, payload.stopped_at)
    if payload.task is not None:
        t = payload.task
        for k, v in svc.check_task(db, user, project, t.task_kind, t.price_item_id, t.work_code,
                                   t.description).items():
            setattr(entry, k, v)
    entry.break_seconds = svc.break_seconds(entry, at)
    entry.paused_at = None
    report = svc.book(db, entry, project, at)
    entry.status, entry.stopped_at = "done", at
    if project.timer_gps and payload.lat is not None and payload.lng is not None:
        entry.stop_lat, entry.stop_lng, entry.stop_acc = payload.lat, payload.lng, payload.acc
    db.commit()
    year, week, day = svc.start_day(entry)
    return {"report_id": report.id, "hours": entry.hours, "day": day, "week": week, "year": year}


@router.post("/discard", status_code=204)
def discard(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    entry = _open(db, user)
    entry.status, entry.stopped_at, entry.paused_at = "discarded", svc.utcnow(), None
    db.commit()


# ── project settings (the project's managers) ─────────────────────────────

def _managed(db: Session, user: User, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if not project or not can_manage_project(db, user, project):
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("/projects/{project_id}/settings")
def get_settings(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return svc.settings_out(_managed(db, user, project_id))


@router.put("/projects/{project_id}/settings")
def put_settings(project_id: int, payload: SettingsIn, db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    project = _managed(db, user, project_id)
    project.timer_round = payload.timer_round
    project.timer_round_mode = None if payload.timer_round_mode == "nearest" else payload.timer_round_mode
    project.timer_gps = payload.timer_gps
    project.remind_start, project.remind_stop = payload.remind_start, payload.remind_stop
    project.remind_days = ",".join(str(d) for d in payload.remind_days)
    db.commit()
    return svc.settings_out(project)
