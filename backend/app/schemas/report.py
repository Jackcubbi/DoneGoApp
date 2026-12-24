from datetime import datetime

from pydantic import BaseModel, field_validator

from app.services.hours import normalize_hours
from app.services.pricing import normalize_quantity


class WorkEntryIn(BaseModel):
    day: str
    hours: str | None = None
    area: str | None = None
    objects: str | None = None
    description: str | None = None
    work_code: int | None = None
    # A price list item of the report's project, and how much of it was done
    price_item_id: int | None = None
    base_item_id: int | None = None  # % surcharge: the item it applies to
    quantity: str | None = None
    @field_validator("quantity", mode="before")
    @classmethod
    def _quantity(cls, v):
        try:
            return normalize_quantity(v)
        except ValueError as e:
            raise ValueError("invalid quantity") from e

    @field_validator("hours", mode="before")
    @classmethod
    def _hours(cls, v):
        # Stored as "7.5" whatever the input looked like ("7,5", "7:30", 7.5)
        try:
            return normalize_hours(v)
        except ValueError as e:
            raise ValueError("invalid hours") from e


class WorkEntryOut(BaseModel):
    id: int
    day: str
    hours: str | None
    area: str | None
    objects: str | None
    description: str | None
    work_code: int | None
    price_item_id: int | None = None
    base_item_id: int | None = None
    quantity: str | None = None
    item_name: str | None = None
    item_kind: str | None = None
    item_unit: str | None = None
    unit_price: float | None = None
    amount: float | None = None
    item_part: int | None = None  # 1: a sub-part of a main item (not counted in m² totals)

    model_config = {"from_attributes": True}


class ReportCreate(BaseModel):
    week_number: int
    year: int
    status: str = "draft"
    project_id: int
    entries: list[WorkEntryIn] = []


class ReportUpdate(BaseModel):
    week_number: int | None = None
    year: int | None = None
    project_id: int | None = None
    entries: list[WorkEntryIn] | None = None


class ReportOut(BaseModel):
    id: int
    user_id: int | None
    project_id: int | None
    week_number: int
    year: int
    status: str
    created_at: datetime
    worker_name: str | None = None
    review_status: str | None = None
    submitted_at: datetime | None = None
    reviewed_at: datetime | None = None
    review_comment: str | None = None
    contractor_status: str | None = None
    forwarded_at: datetime | None = None
    contractor_comment: str | None = None
    # The project's prices for rows without a price list item (None when hidden)
    hour_price: float | None = None
    m2_price: float | None = None
    entries: list[WorkEntryOut] = []

    model_config = {"from_attributes": True}
