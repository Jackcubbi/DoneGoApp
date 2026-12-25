"""Firms (organizations), their members, invites, shared work sites and notifications."""
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint, true

from app.database import Base


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Organization(Base):
    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    business_id = Column(String, nullable=True, unique=True)  # Y-tunnus
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    invite_code = Column(String, nullable=False, unique=True)
    join_open = Column(Boolean, nullable=False, default=True, server_default=true())
    timer_enabled = Column(Boolean, nullable=False, default=True, server_default=true())  # Ajastin
    created_at = Column(DateTime, default=_now)


class OrgMember(Base):
    __tablename__ = "org_members"
    __table_args__ = (UniqueConstraint("org_id", "user_id", name="uq_org_member"),)

    id = Column(Integer, primary_key=True)
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    role = Column(String, nullable=False, default="worker")  # owner | manager | worker
    status = Column(String, nullable=False, default="pending")  # pending | active
    invited_by = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=_now)
    joined_at = Column(DateTime, nullable=True)


class OrgInvite(Base):
    __tablename__ = "org_invites"

    id = Column(Integer, primary_key=True)
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    email = Column(String, nullable=False, index=True)  # lower-case
    user_id = Column(Integer, nullable=True)  # set when invited from the people search
    role = Column(String, nullable=False, default="worker")
    created_by = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=_now)
    accepted_at = Column(DateTime, nullable=True)
    declined_at = Column(DateTime, nullable=True)


class ProjectMember(Base):
    __tablename__ = "project_members"

    project_id = Column(Integer, ForeignKey("projects.id"), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True, index=True)
    price_list_id = Column(Integer, nullable=True)  # the worker's price list; None = no list (no items)
    hour_price = Column(Float, nullable=True)  # the worker's own hour price; None = the project's


class SiteLink(Base):
    """A main contractor's firm project shared with a subcontractor firm."""

    __tablename__ = "site_links"

    id = Column(Integer, primary_key=True)
    parent_project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    sub_org_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    child_project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)
    status = Column(String, nullable=False, default="invited")  # invited | active | ended | declined
    created_by = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=_now)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    type = Column(String, nullable=False)
    data = Column(Text, nullable=False, default="{}")  # JSON: names and ids only
    created_at = Column(DateTime, default=_now, index=True)
    read_at = Column(DateTime, nullable=True)
