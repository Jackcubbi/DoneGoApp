from sqlalchemy import Boolean, Column, Integer, String, DateTime, false, true
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    surname = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    phone = Column(String, nullable=True)
    # company | self_employed | light_entrepreneur | freelancer | employee
    role = Column(String, nullable=True)
    # Business details, entered in Settings; which ones apply depends on the role
    company_name = Column(String, nullable=True)
    business_id = Column(String, nullable=True)        # Y-tunnus
    vat_id = Column(String, nullable=True)
    address = Column(String, nullable=True)
    iban = Column(String, nullable=True)
    employer = Column(String, nullable=True)           # employees
    invoicing_service = Column(String, nullable=True)  # light entrepreneurs
    # Random key in the public image URL; changes on every upload (cache busting)
    avatar_key = Column(String, nullable=True, unique=True)
    # Platform admin (DoneGo operator). Emails in ADMIN_EMAILS are always admins.
    admin_flag = Column("is_admin", Boolean, nullable=False, default=False, server_default=false())
    is_blocked = Column(Boolean, nullable=False, default=False, server_default=false())
    # Firms may find this person by name in their people search (worker roles only)
    discoverable = Column(Boolean, nullable=False, default=True, server_default=true())
    last_login_at = Column(DateTime, nullable=True)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    @property
    def is_protected_admin(self) -> bool:
        """Admin through ADMIN_EMAILS: cannot be demoted, blocked or deleted from the UI."""
        from app.config import settings
        return (self.email or "").lower() in settings.admin_emails

    @property
    def is_admin(self) -> bool:
        return bool(self.admin_flag) or self.is_protected_admin

    reports = relationship("WeeklyReport", back_populates="user")
    work_codes = relationship("WorkCode", back_populates="user")
    projects = relationship("Project", back_populates="user")
