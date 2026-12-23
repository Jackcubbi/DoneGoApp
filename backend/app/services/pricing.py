"""Price list items on report rows: the snapshot and the row's earnings.

A report row may name an item of its project's price list. When the report is saved,
the item's name, kind, unit and price are copied onto the row and the row's amount
(€) is calculated here, so later price list changes never alter a saved report.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.price_item import PriceItem
from app.models.project import Project
from app.models.user import User
from app.services.access import can_manage_project

MAX_QUANTITY = 1_000_000


def parse_quantity(value) -> float | None:
    """'12,5' / '12.5' / 12.5 -> 12.5; empty -> None. Raises ValueError for bad input."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        q = float(value)
    else:
        text = str(value).strip().replace(" ", "").replace(" ", "").replace(",", ".")
        if not text:
            return None
        q = float(text)
    if q != q or q < 0 or q > MAX_QUANTITY:  # NaN, negative, absurd
        raise ValueError("quantity out of range")
    return q


def normalize_quantity(value) -> str | None:
    q = parse_quantity(value)
    return None if q is None else f"{round(q, 3):g}"


def _num(value) -> float:
    try:
        return float(str(value).replace(",", ".")) if value not in (None, "") else 0.0
    except (TypeError, ValueError):
        return 0.0


def prices_visible(db: Session, user: User, project: Project | None) -> bool:
    """Own personal project, a firm project the user manages, or one whose owner shows prices."""
    if project is None:
        return True
    if project.org_id is None:
        return project.user_id == user.id
    return bool(project.show_prices) or can_manage_project(db, user, project)


def project_items(db: Session, project_id: int | None) -> dict[int, PriceItem]:
    if not project_id:
        return {}
    return {i.id: i for i in db.query(PriceItem).filter(PriceItem.project_id == project_id)}


def priced_fields(entry, project: Project | None, items: dict[int, PriceItem]) -> dict:
    """The price columns for one incoming row (WorkEntryIn): snapshot + amount.

    An id that is not in this project's list is ignored (the row becomes a plain row).
    """
    empty = {"price_item_id": None, "base_item_id": None, "quantity": entry.quantity, "item_name": None,
             "item_kind": None, "item_unit": None, "unit_price": None, "amount": None}
    item = items.get(entry.price_item_id) if entry.price_item_id else None
    if item is None:
        return empty

    qty = parse_quantity(entry.quantity)
    out = {**empty, "price_item_id": item.id, "item_name": item.name, "item_kind": item.kind}

    if item.kind == "hourly":
        price = item.price if item.price is not None else (project.hour_price if project else None)
        out.update(item_unit="h", unit_price=price, quantity=None)
        hours = _num(entry.hours)
        out["amount"] = round(hours * price, 2) if price is not None and hours else None
        return out

    if item.kind == "pct":
        base = items.get(entry.base_item_id) if entry.base_item_id else None
        if base is None or base.kind != "qty" or base.price is None:
            out.update(unit_price=item.price)  # no valid base yet: no amount
            return out
        out.update(base_item_id=base.id, item_unit=base.unit, unit_price=item.price)
        if qty is not None and item.price is not None:
            out["amount"] = round(qty * base.price * item.price / 100, 2)
        return out

    # qty: quantity × price, in whatever unit the price list uses
    out.update(item_unit=item.unit, unit_price=item.price)
    if qty is not None and item.price is not None:
        out["amount"] = round(qty * item.price, 2)
    return out


def row_amount(entry, project: Project | None) -> float:
    """The row's earnings: the snapshot amount, or (old-style rows) hours and m² at the project's prices."""
    if entry.price_item_id is not None or entry.item_name:
        return float(entry.amount or 0)
    if project is None:
        return 0.0
    return _num(entry.hours) * float(project.hour_price or 0) + _num(entry.area) * float(project.m2_price or 0)


def plain_priced(entry, project: Project | None) -> bool:
    """A row without an item earns something only when a used measure has a price."""
    if project is None:
        return False
    return bool((_num(entry.hours) > 0 and project.hour_price) or (_num(entry.area) > 0 and project.m2_price))


def report_amount(report, project: Project | None) -> float:
    return round(sum(row_amount(e, project) for e in report.entries), 2)


def delete_price_items(db: Session, project_ids: list[int]) -> None:
    """Remove the price lists of projects being deleted (no commit; sub-parts first)."""
    if not project_ids:
        return
    q = db.query(PriceItem).filter(PriceItem.project_id.in_(project_ids))
    q.filter(PriceItem.parent_id.isnot(None)).delete(synchronize_session=False)
    q.delete(synchronize_session=False)


def apply_prices(data: dict, report, project: Project | None, visible: bool) -> dict:
    """Price fields of a report dict (ReportOut dump) for the universal table.

    Visible: plain rows (work code / description) get their amount too, and the report
    carries the project's hour and m² price. Hidden: every price field is None.
    """
    for out, entry in zip(data["entries"], report.entries):
        if not visible:
            out["unit_price"] = out["amount"] = None
        elif not out.get("item_name"):
            out["amount"] = round(row_amount(entry, project), 2) if plain_priced(entry, project) else None
    if visible and project:
        data["hour_price"], data["m2_price"] = project.hour_price, project.m2_price
    else:  # hidden prices are not even named in the answer
        data.pop("hour_price", None)
        data.pop("m2_price", None)
    return data
