from datetime import datetime

from pydantic import AliasChoices, BaseModel, Field, field_validator

from app.services.hours import normalize_hours
from app.services.pricing import normalize_quantity
from app.services.report_columns import clean_columns

OVERTIME_RATES = {"50", "100", "200"}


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
    overtime: int | None = None  # premium on the row's hours: 50, 100 or 200 (%)
    time_entry_id: int | None = None  # a row the timer made (kept only for the author's own runs)

    @field_validator("overtime", mode="before")
    @classmethod
    def _overtime(cls, v):
        if v in (None, "", 0, "0"):
            return None
        if str(v) not in OVERTIME_RATES:
            raise ValueError("overtime must be 50, 100 or 200")
        return int(v)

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
    overtime: int | None = None  # premium on the row's hours (%)
    time_entry_id: int | None = None  # made by the timer

    model_config = {"from_attributes": True}


class ReportCreate(BaseModel):
    week_number: int
    year: int
    status: str = "draft"
    project_id: int
    entries: list[WorkEntryIn] = []
    columns: list[str] | None = None  # hours / overtime / item; None: hours and item

    @field_validator("columns", mode="before")
    @classmethod
    def _columns(cls, v):
        if v is None:
            return None
        if isinstance(v, str):
            v = v.split(",")
        return clean_columns(v)


class ReportUpdate(BaseModel):
    week_number: int | None = None
    year: int | None = None
    project_id: int | None = None
    entries: list[WorkEntryIn] | None = None
    columns: list[str] | None = None  # None: unchanged

    @field_validator("columns", mode="before")
    @classmethod
    def _columns(cls, v):
        if v is None:
            return None
        if isinstance(v, str):
            v = v.split(",")
        return clean_columns(v)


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
    # The form's switched-on columns (saved, or resolved for older reports)
    columns: list[str] = Field(default_factory=lambda: ["hours", "item"],
                               validation_alias=AliasChoices("resolved_columns", "columns"))
    entries: list[WorkEntryOut] = []

    model_config = {"from_attributes": True}
