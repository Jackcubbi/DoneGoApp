"""Phone reminders: the browser's Web Push subscription."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models.time_entry import PushSubscription
from app.models.user import User

router = APIRouter(prefix="/api/push", tags=["push"])

LANGS = {"fi", "en", "ru", "lv", "et"}


class Keys(BaseModel):
    p256dh: str = Field(min_length=1, max_length=200)
    auth: str = Field(min_length=1, max_length=100)


class SubscriptionIn(BaseModel):
    endpoint: str = Field(min_length=10, max_length=1000, pattern=r"^https://")
    keys: Keys
    lang: str | None = None


class EndpointIn(BaseModel):
    endpoint: str = Field(max_length=1000)


@router.get("/key")
def public_key():
    """The public VAPID key (empty: phone reminders are not set up on this server)."""
    return {"key": settings.VAPID_PUBLIC_KEY}


@router.post("/subscribe", status_code=204)
def subscribe(payload: SubscriptionIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    lang = payload.lang if payload.lang in LANGS else "fi"
    sub = db.query(PushSubscription).filter(PushSubscription.endpoint == payload.endpoint).first()
    if sub is None:
        sub = PushSubscription(endpoint=payload.endpoint)
        db.add(sub)
    # The same browser signed in as someone else now belongs to them
    sub.user_id, sub.p256dh, sub.auth, sub.lang = user.id, payload.keys.p256dh, payload.keys.auth, lang
    db.commit()


@router.post("/unsubscribe", status_code=204)
def unsubscribe(payload: EndpointIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.query(PushSubscription).filter(PushSubscription.endpoint == payload.endpoint,
                                      PushSubscription.user_id == user.id).delete(synchronize_session=False)
    db.commit()
