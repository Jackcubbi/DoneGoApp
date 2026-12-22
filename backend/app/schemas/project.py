from datetime import datetime
from pydantic import BaseModel, field_validator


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

    model_config = {"from_attributes": True}
