"""Default work codes. Every user owns their codes; there are no shared system codes."""
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.work_code import WorkCode

# Starter codes every new user gets as their own (editable, deletable) codes.
DEFAULT_WORK_CODES = [
    (1, "Jalkojen poraus/asennus"),
    (2, "Rungon asennus ja suoristus"),
    (3, "Villan asennus"),
    (4, "Kipsilevyjen asennus"),
]


def add_default_codes(db: Session, user_id: int, defaults=DEFAULT_WORK_CODES) -> None:
    """Give a user the starter codes, skipping numbers the user already has. No commit."""
    have = {c for (c,) in db.query(WorkCode.code).filter(WorkCode.user_id == user_id)}
    for code, description in defaults:
        if code not in have:
            # Descriptions are already Finnish, so the PDF needs no translation
            db.add(WorkCode(code=code, description=description,
                            description_fi=description, user_id=user_id))


def move_system_codes_to_users(db: Session) -> int:
    """One-off migration: copy the old shared system codes (user_id NULL) to every user
    as their own codes, then delete the shared rows. Reports store the code number,
    so existing reports keep their codes. Returns how many shared rows were moved."""
    if db.get_bind().dialect.name == "postgresql":
        # Several app processes may start at once: let only one migrate at a time
        db.execute(text("SELECT pg_advisory_xact_lock(4711001)"))

    system = db.query(WorkCode).filter(WorkCode.user_id.is_(None)).all()
    if not system:
        db.commit()  # releases the advisory lock
        return 0

    defaults = sorted((wc.code, wc.description) for wc in system)
    for (user_id,) in db.query(User.id):
        add_default_codes(db, user_id, defaults)
    for wc in system:
        db.delete(wc)
    db.commit()
    return len(system)
