"""In-app notifications: firm invites, join requests, report reviews, site invites."""
import json

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.firm import Notification
from app.models.user import User
from app.services.accounts import utcnow

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


class ReadIn(BaseModel):
    ids: list[int] | None = None  # None: all


@router.get("")
def list_notifications(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(50)
        .all()
    )
    return [
        {"id": n.id, "type": n.type, "data": json.loads(n.data or "{}"), "created_at": n.created_at,
         "read": n.read_at is not None}
        for n in rows
    ]


@router.get("/count")
def unread_count(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    count = (
        db.query(func.count(Notification.id))
        .filter(Notification.user_id == user.id, Notification.read_at.is_(None))
        .scalar()
    )
    return {"count": count}


@router.post("/read", status_code=204)
def mark_read(payload: ReadIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(Notification).filter(Notification.user_id == user.id, Notification.read_at.is_(None))
    if payload.ids is not None:
        q = q.filter(Notification.id.in_(payload.ids or [-1]))
    q.update({Notification.read_at: utcnow()}, synchronize_session=False)
    db.commit()
