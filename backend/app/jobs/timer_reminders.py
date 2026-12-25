"""Timer reminders, run every 5 minutes by cron:

    */5 * * * * cd <backend> && venv/bin/python -m app.jobs.timer_reminders

- Forgot to start: on a reminder day, from the project's start time, a worker of the
  project who has no timer run and no hours today.
- Forgot to stop: a timer still running after the project's stop time, or for 10 hours.

Each goes in as an in-app notification and as a phone push; at most one of each kind
per person and day.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.firm import Organization, ProjectMember
from app.models.project import Project
from app.models.time_entry import TimeEntry, TimerReminder
from app.models.weekly_report import WeeklyReport
from app.models.work_entry import WorkEntry
from app.services import push
from app.services import timer as svc
from app.services.access import paused_org_ids
from app.services.notify import notify

LATE = timedelta(hours=3)        # a start reminder later than this after the start time is not sent
LONG_RUN = timedelta(hours=10)   # a run this long gets the stop reminder anyway

TEXTS = {
    "start": {
        "fi": ("Ajastin ei ole käynnissä", "Muista käynnistää ajastin: {project}"),
        "en": ("Timer not running", "Remember to start the timer: {project}"),
        "ru": ("Таймер не запущен", "Не забудьте запустить таймер: {project}"),
        "lv": ("Taimeris nav ieslēgts", "Neaizmirstiet ieslēgt taimeri: {project}"),
        "et": ("Taimer ei käi", "Ära unusta taimerit käivitada: {project}"),
    },
    "stop": {
        "fi": ("Ajastin on yhä käynnissä", "Muista lopettaa ajastin: {project}"),
        "en": ("Timer still running", "Remember to stop the timer: {project}"),
        "ru": ("Таймер всё ещё идёт", "Не забудьте остановить таймер: {project}"),
        "lv": ("Taimeris joprojām darbojas", "Neaizmirstiet apturēt taimeri: {project}"),
        "et": ("Taimer käib endiselt", "Ära unusta taimerit peatada: {project}"),
    },
}


def _texts(kind: str, project: str) -> dict:
    return {lang: {"title": t, "body": b.format(project=project)} for lang, (t, b) in TEXTS[kind].items()}


def _hhmm(value: str | None):
    if not value:
        return None
    h, m = value.split(":")
    return int(h), int(m)


def _at(local: datetime, hm) -> datetime:
    return local.replace(hour=hm[0], minute=hm[1], second=0, microsecond=0)


def _days(project: Project) -> set[int]:
    return {int(d) for d in (project.remind_days or "1,2,3,4,5").split(",") if d}


def _already(db: Session, user_id: int, kind: str, day: str) -> bool:
    return db.query(TimerReminder.id).filter(TimerReminder.user_id == user_id, TimerReminder.kind == kind,
                                             TimerReminder.day == day).first() is not None


def _remind(db: Session, user_id: int, kind: str, day: str, project: Project) -> None:
    db.add(TimerReminder(user_id=user_id, kind=kind, day=day))
    notify(db, [user_id], f"timer_{kind}", project=project.name, project_id=project.id)
    push.send(db, user_id, _texts(kind, project.name))


def _workers(db: Session, project: Project) -> list[int]:
    if project.org_id is None:
        return [project.user_id]
    return [uid for (uid,) in db.query(ProjectMember.user_id).filter(ProjectMember.project_id == project.id)]


def _worked_today(db: Session, user_id: int, local: datetime) -> bool:
    """A timer run started today, or hours on today's row of any report this week."""
    start_utc = (local.replace(hour=0, minute=0, second=0, microsecond=0)
                 .astimezone(timezone.utc).replace(tzinfo=None))
    if db.query(TimeEntry.id).filter(TimeEntry.user_id == user_id, TimeEntry.started_at >= start_utc,
                                     TimeEntry.status != "discarded").first():
        return True
    year, week, weekday = local.isocalendar()
    return db.query(WorkEntry.id).join(WeeklyReport, WeeklyReport.id == WorkEntry.report_id).filter(
        WeeklyReport.user_id == user_id, WeeklyReport.year == year, WeeklyReport.week_number == week,
        WorkEntry.day == svc.DAYS[weekday - 1], WorkEntry.hours.isnot(None)).first() is not None


def run(db: Session, now: datetime | None = None) -> list[tuple[int, str]]:
    """Send what is due; returns [(user_id, kind)] sent. Commits."""
    if not svc.enabled(db):
        return []
    now = now or svc.utcnow()
    off = paused_org_ids(db) | {oid for (oid,) in db.query(Organization.id)
                                .filter(Organization.timer_enabled.is_(False))}
    sent: list[tuple[int, str]] = []

    # Forgot to stop: every open run
    for entry in db.query(TimeEntry).filter(TimeEntry.status.in_(svc.OPEN)).all():
        project = db.get(Project, entry.project_id) if entry.project_id else None
        if project is None:
            continue
        local = svc.local_now(entry.tz, now)
        day = local.date().isoformat()
        stop_at = _hhmm(project.remind_stop)
        due = now - entry.started_at >= LONG_RUN
        if stop_at and local >= _at(local, stop_at) and local.isoweekday() in _days(project):
            due = True
        if due and not _already(db, entry.user_id, "stop", day):
            _remind(db, entry.user_id, "stop", day, project)
            sent.append((entry.user_id, "stop"))

    # Forgot to start: projects with a start time, on their reminder days
    projects = db.query(Project).filter(Project.remind_start.isnot(None)).all()
    for project in projects:
        if project.org_id is not None and project.org_id in off:
            continue
        local = svc.local_now(svc.DEFAULT_TZ, now)
        start_at = _at(local, _hhmm(project.remind_start))
        if local.isoweekday() not in _days(project) or not (start_at <= local < start_at + LATE):
            continue
        stop_at = _hhmm(project.remind_stop)
        if stop_at and local >= _at(local, stop_at):
            continue
        day = local.date().isoformat()
        for uid in _workers(db, project):
            if (svc.open_entry(db, uid) or _already(db, uid, "start", day) or _worked_today(db, uid, local)):
                continue
            _remind(db, uid, "start", day, project)
            sent.append((uid, "start"))
    db.commit()
    return sent


def main() -> None:
    from app.database import SessionLocal

    with SessionLocal() as db:
        for uid, kind in run(db):
            print(f"reminded user {uid}: {kind}")


if __name__ == "__main__":
    main()
