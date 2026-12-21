"""Database bootstrap shared by every entry point (uvicorn, Passenger, tests)."""
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.database import engine, Base
import app.models  # noqa: F401  registers all ORM models with Base metadata
from app.services.work_codes import move_system_codes_to_users
from app.services.maintenance import purge_old_rows, sync_admins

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
    ("users", "role", "VARCHAR"),
    ("users", "company_name", "VARCHAR"),
    ("users", "business_id", "VARCHAR"),
    ("users", "vat_id", "VARCHAR"),
    ("users", "address", "VARCHAR"),
    ("users", "iban", "VARCHAR"),
    ("users", "employer", "VARCHAR"),
    ("users", "invoicing_service", "VARCHAR"),
    ("users", "avatar_key", "VARCHAR"),
    ("users", "is_admin", "BOOLEAN NOT NULL DEFAULT FALSE"),
    ("users", "is_blocked", "BOOLEAN NOT NULL DEFAULT FALSE"),
    ("users", "last_login_at", "TIMESTAMP"),
]


def _add_missing_columns() -> None:
    inspector = inspect(engine)
    with engine.begin() as conn:
        for table, col, col_type in _NEW_COLUMNS:
            existing = {c["name"] for c in inspector.get_columns(table)}
            if col not in existing:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {col_type}"))


def init_db() -> None:
    """Create tables, add columns introduced later, and give users their own work codes."""
    Base.metadata.create_all(bind=engine)
    _add_missing_columns()
    with Session(engine) as db:
        move_system_codes_to_users(db)
        sync_admins(db)
        purge_old_rows(db)
