from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


def main_contractor_name(value: str | None) -> str | None:
    """The main contractor (Pääurakoitsija) is stored in capitals, e.g. "PEAB"."""
    if value is None:
        return None
    value = " ".join(value.split()).upper()
    return value or None


class ProjectCreate(BaseModel):
    project_code: str | None = None
    name: str
    address: str | None = None
    general_company: str | None = None
    employer: str | None = None
    hour_price: float | None = None
    m2_price: float | None = None

    @field_validator("general_company")
    @classmethod
    def _main_upper(cls, v):
        return main_contractor_name(v)


class ProjectUpdate(BaseModel):
    project_code: str | None = None
    name: str | None = None
    address: str | None = None
    general_company: str | None = None
    employer: str | None = None
    hour_price: float | None = None
    m2_price: float | None = None

    @field_validator("general_company")
    @classmethod
    def _main_upper(cls, v):
        return main_contractor_name(v)


class ProjectOut(BaseModel):
    id: int
    user_id: int
    project_code: str | None
    name: str
    address: str | None
    general_company: str | None
    employer: str | None
    hour_price: float | None
    m2_price: float | None
    created_at: datetime
    org_id: int | None = None
    parent_project_id: int | None = None
    org: dict | None = None  # {id, name} for a firm project
    can_manage: bool = True
    show_prices: bool = False
    price_item_count: int = 0

    model_config = {"from_attributes": True}


# ── price list (hinnasto) ─────────────────────────────────────────────

PriceKind = Literal["qty", "hourly", "pct"]
MAX_PRICE_ITEMS = 1000


class PriceItemIn(BaseModel):
    """One item; `unit` is free text as in the project's own price document."""
    id: int | None = None  # an existing item keeps its id (report rows point to it)
    code: str | None = Field(default=None, max_length=30)
    name: str = Field(min_length=1, max_length=300)
    kind: PriceKind = "qty"
    unit: str | None = Field(default=None, max_length=20)
    price: float | None = Field(default=None, ge=0, le=1_000_000)
    children: list["PriceItemIn"] = []

    @field_validator("name", "code", "unit", mode="before")
    @classmethod
    def _strip(cls, v):
        return " ".join(v.split()) if isinstance(v, str) else v

    @field_validator("children")
    @classmethod
    def _one_level(cls, v):
        if any(c.children for c in v):
            raise ValueError("sub-parts can't have sub-parts")
        return v


class PriceListIn(BaseModel):
    items: list[PriceItemIn] = []
    notes: str | None = Field(default=None, max_length=5000)
    show_prices: bool | None = None  # firm projects only

    @field_validator("items")
    @classmethod
    def _limit(cls, v):
        if sum(1 + len(i.children) for i in v) > MAX_PRICE_ITEMS:
            raise ValueError(f"at most {MAX_PRICE_ITEMS} items")
        return v


MAX_PRICE_LISTS = 30


class PriceListCreateIn(BaseModel):
    """A new list of a firm project: empty, or a copy of one of the project's lists."""
    name: str = Field(min_length=1, max_length=60)
    copy_from_list_id: int | None = None

    @field_validator("name", mode="before")
    @classmethod
    def _strip(cls, v):
        return " ".join(v.split()) if isinstance(v, str) else v


class PriceListMetaIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=60)
    is_default: bool | None = None  # only True: make this the default list

    @field_validator("name", mode="before")
    @classmethod
    def _strip(cls, v):
        return " ".join(v.split()) if isinstance(v, str) else v


class WorkerListIn(BaseModel):
    price_list_id: int | None = None  # None: no list (the worker sees no items)


class WorkerHourPriceIn(BaseModel):
    hour_price: float | None = Field(default=None, ge=0, lt=10000)  # None: the project's hour price


class PriceOverrideIn(BaseModel):
    item_id: int
    price: float | None = Field(default=None, ge=0, le=1_000_000)  # None: back to the list price


class PriceOverridesIn(BaseModel):
    items: list[PriceOverrideIn] = Field(default=[], max_length=MAX_PRICE_ITEMS)
