"""Web Push to the user's phones and browsers (VAPID). Quiet when not configured."""
import json
import logging

from sqlalchemy.orm import Session

from app.config import settings
from app.models.time_entry import PushSubscription

log = logging.getLogger(__name__)


def configured() -> bool:
    return bool(settings.VAPID_PUBLIC_KEY and settings.VAPID_PRIVATE_KEY)


def _send(sub: PushSubscription, payload: dict) -> int | None:
    """Send one message; returns the push service's error status, or None when sent."""
    from pywebpush import WebPushException, webpush  # only needed where push is used

    try:
        webpush(
            subscription_info={"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}},
            data=json.dumps(payload, ensure_ascii=False),
            vapid_private_key=settings.VAPID_PRIVATE_KEY,
            vapid_claims={"sub": settings.VAPID_SUBJECT},
            ttl=60 * 60,
        )
        return None
    except WebPushException as e:
        return getattr(e.response, "status_code", 0) or 0


def send(db: Session, user_id: int, texts: dict[str, dict], url: str = "/dashboard") -> int:
    """Push to every subscription of the user, in the language it was made in.

    texts: {"fi": {"title": ..., "body": ...}, "en": {...}, ...}. Subscriptions the push
    service no longer knows (404/410) are removed. Returns how many were sent (no commit).
    """
    if not configured():
        return 0
    sent = 0
    for sub in db.query(PushSubscription).filter(PushSubscription.user_id == user_id).all():
        text = texts.get(sub.lang or "fi") or texts["fi"]
        status = _send(sub, {**text, "url": url})
        if status is None:
            sent += 1
        elif status in (404, 410):
            db.delete(sub)
        else:
            log.warning("push failed with status %s", status)
    return sent
