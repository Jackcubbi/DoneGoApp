from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from app.database import Base
from app.services.report_columns import resolve_columns


class WeeklyReport(Base):
    __tablename__ = "weekly_reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # NULL: author deleted, firm keeps the record
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)
    week_number = Column(Integer, nullable=False)
    year = Column(Integer, nullable=False)
    status = Column(String, default="draft")  # draft | saved | sent
    worker_name = Column(String, nullable=True)
    # Firm review: submitted | approved | returned (NULL on personal projects)
    review_status = Column(String, nullable=True, index=True)
    submitted_at = Column(DateTime, nullable=True)
    reviewed_by = Column(Integer, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    review_comment = Column(String, nullable=True)
    # Subcontractor -> main contractor: forwarded | accepted | returned
    contractor_status = Column(String, nullable=True, index=True)
    forwarded_at = Column(DateTime, nullable=True)
    contractor_comment = Column(String, nullable=True)
    # The form's switched-on columns: "hours,overtime,item" (NULL: saved before the switches)
    columns = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="reports")
    project = relationship("Project", back_populates="reports")
    entries = relationship(
        "WorkEntry", back_populates="report", cascade="all, delete-orphan"
    )

    @property
    def resolved_columns(self) -> list[str]:
        return resolve_columns(self.columns, self.entries)
