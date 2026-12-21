"""Support Room: tickets with a chat thread between a user and the admins."""
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, LargeBinary, String, Text

from app.database import Base


def _now():
    return datetime.now(timezone.utc)


class SupportTicket(Base):
    __tablename__ = "support_tickets"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    subject = Column(String, nullable=False)
    category = Column(String, nullable=False)  # question | bug | account | billing | idea
    status = Column(String, nullable=False, default="open", index=True)  # open | answered | closed
    created_at = Column(DateTime, default=_now)
    last_message_at = Column(DateTime, default=_now)
    last_user_message_at = Column(DateTime, nullable=True)
    last_admin_message_at = Column(DateTime, nullable=True)
    user_read_at = Column(DateTime, nullable=True)
    admin_read_at = Column(DateTime, nullable=True)


class SupportMessage(Base):
    __tablename__ = "support_messages"

    id = Column(Integer, primary_key=True)
    ticket_id = Column(Integer, ForeignKey("support_tickets.id"), nullable=False, index=True)
    author_id = Column(Integer, nullable=True)  # None once the author's account is deleted
    is_admin = Column(Boolean, nullable=False, default=False)
    body = Column(Text, nullable=False)
    created_at = Column(DateTime, default=_now)


class SupportAttachment(Base):
    """Screenshot re-encoded to WebP (max 1600 px, metadata stripped)."""

    __tablename__ = "support_attachments"

    id = Column(Integer, primary_key=True)
    message_id = Column(Integer, ForeignKey("support_messages.id"), nullable=False, index=True)
    data = Column(LargeBinary, nullable=False)
    width = Column(Integer, nullable=False)
    height = Column(Integer, nullable=False)


class CannedReply(Base):
    __tablename__ = "canned_replies"

    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    created_at = Column(DateTime, default=_now)
