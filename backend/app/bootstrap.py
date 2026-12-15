"""Database bootstrap shared by every entry point (uvicorn, Passenger, tests)."""
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.database import engine, Base
import app.models  # noqa: F401  registers all ORM models with Base metadata
from app.models.work_code import WorkCode

DEFAULT_WORK_CODES = [
    (1, "Jalkojen poraus/asennus"),
    (2, "Rungon asennus ja suoristus"),
    (3, "Villan asennus"),
    (4, "Kipsilevyjen asennus"),
]

# Columns added after the first release; created on older databases.
_NEW_COLUMNS = [
    ("work_entries", "area", "VARCHAR"),
    ("work_entries", "objects", "VARCHAR"),
    ("work_entries", "description", "VARCHAR"),
    ("weekly_reports", "project_id", "INTEGER"),
    ("work_codes", "description_fi", "VARCHAR"),
    ("work_entries", "objects_fi", "VARCHAR"),
    ("projects", "hour_price", "REAL"),
    ("projects", "m2_price", "REAL"),
]


def _add_missing_columns() -> None:
    inspector = inspect(engine)
    with engine.begin() as conn:
        for table, col, col_type in _NEW_COLUMNS:
            existing = {c["name"] for c in inspector.get_columns(table)}
            if col not in existing:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {col_type}"))


def _seed_work_codes() -> None:
    with Session(engine) as db:
        for code, desc in DEFAULT_WORK_CODES:
            exists = (
                db.query(WorkCode)
                .filter(WorkCode.code == code, WorkCode.user_id == None)  # noqa: E711
                .first()
            )
            if not exists:
                db.add(WorkCode(code=code, description=desc, user_id=None))
        db.commit()


def init_db() -> None:
    """Create tables, add columns introduced later, and seed system work codes."""
    Base.metadata.create_all(bind=engine)
    _add_missing_columns()
    _seed_work_codes()
