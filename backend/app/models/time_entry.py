from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String

from app.database import Base


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class TimeEntry(Base):
    """One run of the timer (Ajastin): Start -> breaks -> Stop, booked into the week report.

    Times are naive UTC like the rest of the app; `tz` is the worker's zone at Start,
    which decides the report day and week.
    """
    __tablename__ = "time_entries"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    status = Column(String, nullable=False, default="running")  # running | paused | done | discarded
    started_at = Column(DateTime, nullable=False, default=_now)
    stopped_at = Column(DateTime, nullable=True)
    paused_at = Column(DateTime, nullable=True)  # the current break started
    break_seconds = Column(Integer, nullable=False, default=0)
    tz = Column(String, nullable=False, default="Europe/Helsinki")
    # The task: an hourly price item, a work code, an own description, or none
    task_kind = Column(String, nullable=False, default="none")  # item | code | own | none
    price_item_id = Column(Integer, nullable=True)
    work_code = Column(Integer, nullable=True)
    description = Column(String, nullable=True)
    # Location only at Start and Stop, when the project asks for it
    start_lat = Column(Float, nullable=True)
    start_lng = Column(Float, nullable=True)
    start_acc = Column(Float, nullable=True)
    stop_lat = Column(Float, nullable=True)
    stop_lng = Column(Float, nullable=True)
    stop_acc = Column(Float, nullable=True)
    hours = Column(String, nullable=True)  # the booked (rounded) hours
    report_id = Column(Integer, nullable=True, index=True)
    created_at = Column(DateTime, default=_now)


class TimerReminder(Base):
    """A reminder sent: at most one of each kind per user and day."""
    __tablename__ = "timer_reminders"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    kind = Column(String, nullable=False)  # start | stop
    day = Column(String, nullable=False)   # local date "2026-12-25"
    created_at = Column(DateTime, default=_now)


class PushSubscription(Base):
    """A browser's Web Push subscription (phone reminders)."""
    __tablename__ = "push_subscriptions"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    endpoint = Column(String, nullable=False, unique=True)
    p256dh = Column(String, nullable=False)
    auth = Column(String, nullable=False)
    lang = Column(String, nullable=True)  # the app language when subscribing (fi en ru lv et)
    created_at = Column(DateTime, default=_now)
