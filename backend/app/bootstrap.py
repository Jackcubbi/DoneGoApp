"""Database bootstrap shared by every entry point (uvicorn, Passenger, tests)."""
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.database import engine, Base
import app.models  # noqa: F401  registers all ORM models with Base metadata
from app.services.work_codes import move_system_codes_to_users
from app.services.maintenance import purge_old_rows, sync_admins
from app.services.firm_sync import backfill_firms, drop_managers
from app.services.pricing import backfill_item_part, ensure_default_price_lists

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
    ("projects", "org_id", "INTEGER"),
    ("projects", "parent_project_id", "INTEGER"),
    ("weekly_reports", "worker_name", "VARCHAR"),
    ("weekly_reports", "review_status", "VARCHAR"),
    ("weekly_reports", "submitted_at", "TIMESTAMP"),
    ("weekly_reports", "reviewed_by", "INTEGER"),
    ("weekly_reports", "reviewed_at", "TIMESTAMP"),
    ("weekly_reports", "review_comment", "VARCHAR"),
    ("weekly_reports", "contractor_status", "VARCHAR"),
    ("weekly_reports", "forwarded_at", "TIMESTAMP"),
    ("weekly_reports", "contractor_comment", "VARCHAR"),
    ("users", "discoverable", "BOOLEAN NOT NULL DEFAULT TRUE"),
    ("org_invites", "user_id", "INTEGER"),
    ("projects", "show_prices", "BOOLEAN NOT NULL DEFAULT FALSE"),
    ("projects", "price_notes", "TEXT"),
    ("work_entries", "price_item_id", "INTEGER"),
    ("work_entries", "base_item_id", "INTEGER"),
    ("work_entries", "quantity", "VARCHAR"),
    ("work_entries", "item_name", "VARCHAR"),
    ("work_entries", "item_kind", "VARCHAR"),
    ("work_entries", "item_unit", "VARCHAR"),
    ("work_entries", "unit_price", "REAL"),
    ("work_entries", "amount", "REAL"),
    ("work_entries", "item_part", "INTEGER"),
    ("work_entries", "overtime", "INTEGER"),
    ("weekly_reports", "columns", "VARCHAR"),
    ("project_members", "hour_price", "FLOAT"),
    ("price_items", "price_list_id", "INTEGER"),
    ("project_members", "price_list_id", "INTEGER"),
    ("work_entries", "time_entry_id", "INTEGER"),
    ("projects", "timer_round", "INTEGER NOT NULL DEFAULT 0"),
    ("projects", "timer_round_mode", "VARCHAR"),
    ("projects", "timer_gps", "BOOLEAN NOT NULL DEFAULT FALSE"),
    ("projects", "remind_start", "VARCHAR"),
    ("projects", "remind_stop", "VARCHAR"),
    ("projects", "remind_days", "VARCHAR"),
    ("organizations", "timer_enabled", "BOOLEAN NOT NULL DEFAULT TRUE"),
]


def _add_missing_columns() -> None:
    inspector = inspect(engine)
    with engine.begin() as conn:
        for table, col, col_type in _NEW_COLUMNS:
            existing = {c["name"] for c in inspector.get_columns(table)}
            if col not in existing:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {col_type}"))
        # Firm records outlive a deleted author: weekly_reports.user_id may be NULL
        if engine.dialect.name == "postgresql":
            cols = {c["name"]: c for c in inspector.get_columns("weekly_reports")}
            if not cols["user_id"]["nullable"]:
                conn.execute(text("ALTER TABLE weekly_reports ALTER COLUMN user_id DROP NOT NULL"))


def init_db() -> None:
    """Create tables, add columns introduced later, and give users their own work codes."""
    Base.metadata.create_all(bind=engine)
    _add_missing_columns()
    with Session(engine) as db:
        move_system_codes_to_users(db)
        sync_admins(db)
        backfill_firms(db)  # company accounts with company details get their firm
        drop_managers(db)  # only owners run firms for now
        ensure_default_price_lists(db)  # one project price list -> the project's default list
        backfill_item_part(db)  # saved price-list rows: whole item or a sub-part (m² totals)
        # Hours are stored with a dot ("7.5"); older rows may have a comma
        db.execute(text("UPDATE work_entries SET hours = REPLACE(hours, ',', '.') WHERE hours LIKE '%,%'"))
        db.commit()
        purge_old_rows(db)
