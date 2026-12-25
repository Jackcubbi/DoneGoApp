"""App-wide settings stored in the database and changed by admins."""
import json

from sqlalchemy.orm import Session

from app.models.admin import AppSetting

DEFAULTS = {
    "registration_open": True,
    "announcement": {"text": "", "level": "info", "active": False},
    "deepl_enabled": True,
    "time_tracking_enabled": True,
}


def get_all(db: Session) -> dict:
    stored = {row.key: json.loads(row.value) for row in db.query(AppSetting).all()}
    return {key: stored.get(key, default) for key, default in DEFAULTS.items()}


def get(db: Session, key: str):
    row = db.get(AppSetting, key)
    return json.loads(row.value) if row else DEFAULTS[key]


def update(db: Session, changes: dict) -> dict:
    """Store the given settings (no commit); returns {key: [old, new]} for what changed."""
    current = get_all(db)
    diff = {}
    for key, value in changes.items():
        if key not in DEFAULTS or current[key] == value:
            continue
        diff[key] = [current[key], value]
        row = db.get(AppSetting, key)
        if row is None:
            db.add(AppSetting(key=key, value=json.dumps(value)))
        else:
            row.value = json.dumps(value)
    return diff
