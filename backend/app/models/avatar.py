from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, LargeBinary

from app.database import Base


class Avatar(Base):
    """Profile image: a 256x256 WebP kept in the database (~15-30 KB)."""

    __tablename__ = "avatars"

    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    data = Column(LargeBinary, nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
