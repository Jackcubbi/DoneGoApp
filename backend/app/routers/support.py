"""Support Room: users open tickets and chat with admins inside the app.

Polling-friendly (no WebSockets): the app refreshes an open thread every ~10 s
and the unread counters every minute.
"""
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import case, func, or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_admin_user, get_current_user
from app.models.support import CannedReply, SupportAttachment, SupportMessage, SupportTicket
from app.models.user import User
from app.services import audit
from app.services.accounts import utcnow
from app.services.avatar import MAX_UPLOAD_BYTES, InvalidImage, make_image

router = APIRouter(prefix="/api/support", tags=["support"])
admin_router = APIRouter(prefix="/api/admin/support", tags=["admin-support"])

CATEGORIES = ("question", "bug", "account", "billing", "idea")
STATUSES = ("open", "answered", "closed")
MAX_OPEN_TICKETS = 5
MAX_MESSAGES_PER_HOUR = 30
MAX_ATTACHMENTS = 3
MAX_BODY = 5000
MAX_IMAGE_SIDE = 1600
PAGE_SIZE = 25


# ── helpers ─────────────────────────────────────────────────────────────

def _clean_body(body: str) -> str:
    body = (body or "").strip()
    if not body or len(body) > MAX_BODY:
        raise HTTPException(status_code=422, detail=f"Message must be 1-{MAX_BODY} characters")
    return body


async def _read_images(files: list[UploadFile]) -> list[tuple[bytes, int, int]]:
    files = [f for f in files or [] if f and f.filename]
    if len(files) > MAX_ATTACHMENTS:
        raise HTTPException(status_code=422, detail=f"At most {MAX_ATTACHMENTS} images")
    images = []
    for f in files:
        raw = await f.read(MAX_UPLOAD_BYTES + 1)
        if len(raw) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="Image too large")
        try:
            images.append(make_image(raw, MAX_IMAGE_SIDE, quality=80))
        except InvalidImage:
            raise HTTPException(status_code=400, detail="Not a supported image")
    return images


def _check_rate(db: Session, user: User) -> None:
    since = utcnow() - timedelta(hours=1)
    sent = (
        db.query(func.count(SupportMessage.id))
        .filter(SupportMessage.author_id == user.id, SupportMessage.created_at >= since)
        .scalar()
    )
    if sent >= MAX_MESSAGES_PER_HOUR:
        raise HTTPException(status_code=429, detail="Too many messages")


def _add_message(db: Session, ticket: SupportTicket, author: User, body: str,
                 images: list, *, as_admin: bool) -> SupportMessage:
    now = utcnow()
    msg = SupportMessage(ticket_id=ticket.id, author_id=author.id, is_admin=as_admin,
                         body=body, created_at=now)
    db.add(msg)
    db.flush()
    for data, w, h in images:
        db.add(SupportAttachment(message_id=msg.id, data=data, width=w, height=h))
    ticket.last_message_at = now
    if as_admin:
        ticket.last_admin_message_at = now
        ticket.admin_read_at = now
        ticket.status = "answered"
    else:
        ticket.last_user_message_at = now
        ticket.user_read_at = now
        ticket.status = "open"
    return msg


def _user_unread(t: SupportTicket) -> bool:
    return bool(t.last_admin_message_at and (t.user_read_at is None or t.last_admin_message_at > t.user_read_at))


def _admin_unread(t: SupportTicket) -> bool:
    return bool(t.last_user_message_at and (t.admin_read_at is None or t.last_user_message_at > t.admin_read_at))


def _ticket_summary(t: SupportTicket, *, for_admin: bool, user: User | None = None) -> dict:
    data = {
        "id": t.id,
        "subject": t.subject,
        "category": t.category,
        "status": t.status,
        "created_at": t.created_at,
        "last_message_at": t.last_message_at,
        "unread": _admin_unread(t) if for_admin else _user_unread(t),
    }
    if for_admin and user is not None:
        data["user"] = {"id": user.id, "name": f"{user.name} {user.surname}",
                        "email": user.email, "role": user.role}
    return data


def _thread(db: Session, t: SupportTicket, *, for_admin: bool) -> dict:
    messages = (
        db.query(SupportMessage).filter(SupportMessage.ticket_id == t.id)
        .order_by(SupportMessage.created_at, SupportMessage.id).all()
    )
    ids = [m.id for m in messages]
    atts: dict[int, list] = {}
    if ids:
        rows = (
            db.query(SupportAttachment.id, SupportAttachment.message_id,
                     SupportAttachment.width, SupportAttachment.height)
            .filter(SupportAttachment.message_id.in_(ids)).order_by(SupportAttachment.id).all()
        )
        for att_id, msg_id, w, h in rows:
            atts.setdefault(msg_id, []).append({"id": att_id, "width": w, "height": h})
    owner = db.get(User, t.user_id)
    data = _ticket_summary(t, for_admin=for_admin, user=owner)
    data["messages"] = [
        {"id": m.id, "is_admin": m.is_admin, "body": m.body, "created_at": m.created_at,
         "attachments": atts.get(m.id, [])}
        for m in messages
    ]
    return data


def _own_ticket(db: Session, ticket_id: int, user: User) -> SupportTicket:
    t = db.get(SupportTicket, ticket_id)
    if t is None or t.user_id != user.id:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return t


# ── user side ───────────────────────────────────────────────────────────

@router.get("/tickets")
def my_tickets(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    tickets = (
        db.query(SupportTicket).filter(SupportTicket.user_id == user.id)
        .order_by(SupportTicket.last_message_at.desc()).all()
    )
    return [_ticket_summary(t, for_admin=False) for t in tickets]


@router.post("/tickets", status_code=201)
async def create_ticket(
    subject: str = Form(...),
    category: str = Form("question"),
    body: str = Form(...),
    files: list[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    subject = subject.strip()
    if not 1 <= len(subject) <= 120:
        raise HTTPException(status_code=422, detail="Subject must be 1-120 characters")
    if category not in CATEGORIES:
        raise HTTPException(status_code=422, detail="Unknown category")
    body = _clean_body(body)
    open_count = (
        db.query(func.count(SupportTicket.id))
        .filter(SupportTicket.user_id == user.id, SupportTicket.status != "closed").scalar()
    )
    if open_count >= MAX_OPEN_TICKETS:
        raise HTTPException(status_code=429, detail="Too many open tickets")
    _check_rate(db, user)
    images = await _read_images(files)

    now = utcnow()
    ticket = SupportTicket(user_id=user.id, subject=subject, category=category, status="open",
                           created_at=now, last_message_at=now)
    db.add(ticket)
    db.flush()
    _add_message(db, ticket, user, body, images, as_admin=False)
    db.commit()
    return _thread(db, ticket, for_admin=False)


@router.get("/tickets/{ticket_id}")
def my_ticket(ticket_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    t = _own_ticket(db, ticket_id, user)
    if _user_unread(t):
        t.user_read_at = utcnow()
        db.commit()
    return _thread(db, t, for_admin=False)


@router.post("/tickets/{ticket_id}/messages")
async def reply(
    ticket_id: int,
    body: str = Form(...),
    files: list[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    t = _own_ticket(db, ticket_id, user)
    body = _clean_body(body)
    _check_rate(db, user)
    images = await _read_images(files)
    _add_message(db, t, user, body, images, as_admin=False)  # reopens the ticket
    db.commit()
    return _thread(db, t, for_admin=False)


@router.post("/tickets/{ticket_id}/close")
def close_ticket(ticket_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    t = _own_ticket(db, ticket_id, user)
    t.status = "closed"
    db.commit()
    return _thread(db, t, for_admin=False)


@router.get("/unread")
def my_unread(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    tickets = db.query(SupportTicket).filter(
        SupportTicket.user_id == user.id, SupportTicket.last_admin_message_at.isnot(None)
    ).all()
    return {"count": sum(1 for t in tickets if _user_unread(t))}


@router.get("/attachments/{attachment_id}")
def attachment(attachment_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = (
        db.query(SupportAttachment, SupportTicket.user_id)
        .join(SupportMessage, SupportMessage.id == SupportAttachment.message_id)
        .join(SupportTicket, SupportTicket.id == SupportMessage.ticket_id)
        .filter(SupportAttachment.id == attachment_id).first()
    )
    if row is None or (row[1] != user.id and not user.is_admin):
        raise HTTPException(status_code=404, detail="Not found")
    return Response(content=row[0].data, media_type="image/webp",
                    headers={"Cache-Control": "private, max-age=86400"})


# ── admin side ──────────────────────────────────────────────────────────

class StatusChange(BaseModel):
    status: Literal["open", "answered", "closed"]


class CannedIn(BaseModel):
    title: str = Field(min_length=1, max_length=80)
    body: str = Field(min_length=1, max_length=MAX_BODY)


@admin_router.get("/tickets")
def inbox(
    status: str = Query("", pattern="^(|open|answered|closed)$"),
    category: str = "",
    q: str = "",
    page: int = Query(1, ge=1),
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    query = db.query(SupportTicket, User).join(User, User.id == SupportTicket.user_id)
    if status:
        query = query.filter(SupportTicket.status == status)
    if category:
        query = query.filter(SupportTicket.category == category)
    if q.strip():
        like = f"%{q.strip().lower()}%"
        query = query.filter(or_(
            func.lower(SupportTicket.subject).like(like),
            func.lower(User.email).like(like),
            func.lower(User.name).like(like),
            func.lower(User.surname).like(like),
        ))
    if status == "open":
        # Oldest waiting first
        order = [SupportTicket.last_user_message_at.asc()]
    else:
        rank = case((SupportTicket.status == "open", 0), (SupportTicket.status == "answered", 1), else_=2)
        order = [rank, SupportTicket.last_message_at.desc()]
    total = query.count()
    rows = query.order_by(*order, SupportTicket.id.desc()).offset((page - 1) * PAGE_SIZE).limit(PAGE_SIZE).all()
    return {
        "total": total,
        "page": page,
        "page_size": PAGE_SIZE,
        "items": [_ticket_summary(t, for_admin=True, user=u) for t, u in rows],
    }


@admin_router.get("/tickets/{ticket_id}")
def admin_ticket(ticket_id: int, db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    t = db.get(SupportTicket, ticket_id)
    if t is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    if _admin_unread(t):
        t.admin_read_at = utcnow()
        db.commit()
    return _thread(db, t, for_admin=True)


@admin_router.post("/tickets/{ticket_id}/messages")
async def admin_reply(
    ticket_id: int,
    request: Request,
    body: str = Form(...),
    files: list[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    t = db.get(SupportTicket, ticket_id)
    if t is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    body = _clean_body(body)
    images = await _read_images(files)
    _add_message(db, t, admin, body, images, as_admin=True)
    audit.log(db, "support_reply", actor_id=admin.id, target_user_id=t.user_id,
              details={"ticket": t.id}, request=request)
    db.commit()
    return _thread(db, t, for_admin=True)


@admin_router.post("/tickets/{ticket_id}/status")
def admin_status(ticket_id: int, payload: StatusChange, request: Request,
                 db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    t = db.get(SupportTicket, ticket_id)
    if t is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    if t.status != payload.status:
        audit.log(db, "support_status", actor_id=admin.id, target_user_id=t.user_id,
                  details={"ticket": t.id, "status": [t.status, payload.status]}, request=request)
        t.status = payload.status
        db.commit()
    return _thread(db, t, for_admin=True)


@admin_router.get("/unread")
def admin_unread(db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    waiting = db.query(SupportTicket).filter(SupportTicket.status == "open").all()
    return {"count": sum(1 for t in waiting if _admin_unread(t)), "open": len(waiting)}


@admin_router.get("/canned")
def list_canned(db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    rows = db.query(CannedReply).order_by(func.lower(CannedReply.title)).all()
    return [{"id": r.id, "title": r.title, "body": r.body} for r in rows]


@admin_router.post("/canned", status_code=201)
def add_canned(payload: CannedIn, db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    row = CannedReply(title=payload.title.strip(), body=payload.body.strip())
    db.add(row)
    db.commit()
    return {"id": row.id, "title": row.title, "body": row.body}


@admin_router.put("/canned/{canned_id}")
def edit_canned(canned_id: int, payload: CannedIn, db: Session = Depends(get_db),
                admin: User = Depends(get_admin_user)):
    row = db.get(CannedReply, canned_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Not found")
    row.title, row.body = payload.title.strip(), payload.body.strip()
    db.commit()
    return {"id": row.id, "title": row.title, "body": row.body}


@admin_router.delete("/canned/{canned_id}", status_code=204)
def delete_canned(canned_id: int, db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    db.query(CannedReply).filter(CannedReply.id == canned_id).delete()
    db.commit()
    return Response(status_code=204)
