"""Price list items on report rows: the snapshot and the row's earnings.

A report row may name an item of its project's price list. When the report is saved,
the item's name, kind, unit and price are copied onto the row and the row's amount
(€) is calculated here, so later price list changes never alter a saved report.

A project may have several price lists (firm projects: one per group of workers).
A worker uses the list they are assigned to (the default one otherwise), with their
own overrides on top: `effective_items` gives exactly the prices that worker gets.
"""
from __future__ import annotations

from types import SimpleNamespace

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.firm import ProjectMember
from app.models.price_item import PriceItem, PriceList, PriceOverride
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


def overtime_factor(entry) -> float:
    """Overtime hours earn a premium on the hour price: +50 % → 1.5 ×, +200 % → 3 ×."""
    return 1 + (getattr(entry, "overtime", None) or 0) / 100


def prices_visible(db: Session, user: User, project: Project | None) -> bool:
    """Own personal project, a firm project the user manages, or one whose owner shows prices."""
    if project is None:
        return True
    if project.org_id is None:
        return project.user_id == user.id
    return bool(project.show_prices) or can_manage_project(db, user, project)


DEFAULT_LIST_NAME = "Hinnasto"


def default_list(db: Session, project_id: int, *, create: bool = True) -> PriceList | None:
    """The project's default list (made on first use, with the project's old notes)."""
    lists = (db.query(PriceList).filter(PriceList.project_id == project_id)
             .order_by(PriceList.position, PriceList.id).all())
    found = next((pl for pl in lists if pl.is_default), None) or (lists[0] if lists else None)
    if found is not None:
        found.is_default = True
        return found
    if not create:
        return None
    project = db.get(Project, project_id)
    found = PriceList(project_id=project_id, name=DEFAULT_LIST_NAME, position=0, is_default=True,
                      notes=project.price_notes if project else None)
    db.add(found)
    db.flush()
    return found


def member_list(db: Session, project: Project, user_id: int | None) -> PriceList | None:
    """The list a user reports with. A personal project has one list. In a firm project a
    worker gets only the list the company chose for them: none chosen, no list."""
    if project.org_id is None:
        return default_list(db, project.id, create=False)
    if not user_id:
        return None
    pm = db.query(ProjectMember).filter(ProjectMember.project_id == project.id,
                                        ProjectMember.user_id == user_id).first()
    if pm and pm.price_list_id:
        pl = db.get(PriceList, pm.price_list_id)
        if pl is not None and pl.project_id == project.id:
            return pl
    return None


def list_items(db: Session, list_id: int) -> list[PriceItem]:
    return (db.query(PriceItem).filter(PriceItem.price_list_id == list_id)
            .order_by(PriceItem.position, PriceItem.id).all())


def overrides_for(db: Session, user_id: int, item_ids) -> dict[int, float]:
    item_ids = list(item_ids)
    if not item_ids:
        return {}
    rows = db.query(PriceOverride).filter(PriceOverride.user_id == user_id,
                                          PriceOverride.item_id.in_(item_ids))
    return {o.item_id: o.price for o in rows}


def effective_items(db: Session, project: Project | None, user_id: int | None) -> dict[int, SimpleNamespace]:
    """id -> the item as this user gets it: their list, their own prices on top.

    Detached copies (`price` = the user's price, `list_price` = the list's), so nothing
    here is ever written back to the list.
    """
    if project is None:
        return {}
    pl = member_list(db, project, user_id)
    if pl is None:
        return {}
    items = list_items(db, pl.id)
    own = overrides_for(db, user_id, (i.id for i in items)) if project.org_id is not None and user_id else {}
    return {
        i.id: SimpleNamespace(id=i.id, parent_id=i.parent_id, position=i.position, code=i.code, name=i.name,
                              kind=i.kind, unit=i.unit, price=own.get(i.id, i.price), list_price=i.price,
                              overridden=i.id in own, price_list_id=i.price_list_id)
        for i in items
    }


class _RatedProject:
    """A project as one worker is paid on it: their own hour price in place of the
    project's. Read-only; every other attribute is the project's own."""

    def __init__(self, project: Project, hour_price: float):
        self._project = project
        self.hour_price = hour_price

    def __getattr__(self, name):
        return getattr(self._project, name)


def rated_project(db: Session, project: Project | None, user_id: int | None):
    """The project with this worker's own hour price (firm projects), else the project itself."""
    if project is None or project.org_id is None or not user_id:
        return project
    rate = (db.query(ProjectMember.hour_price)
            .filter(ProjectMember.project_id == project.id, ProjectMember.user_id == user_id).scalar())
    return project if rate is None else _RatedProject(project, rate)


def ensure_default_price_lists(db: Session) -> int:
    """Startup: items made before lists existed go to their project's default list, and the
    project's workers (who saw that one list until now) are put on it, so nothing changes
    for them. Returns how many projects were moved; running it again changes nothing."""
    if db.get_bind().dialect.name == "postgresql":
        # Several app processes may start at once: let only one migrate at a time
        db.execute(text("SELECT pg_advisory_xact_lock(4711002)"))
    project_ids = [pid for (pid,) in db.query(PriceItem.project_id)
                   .filter(PriceItem.price_list_id.is_(None)).distinct()]
    for pid in project_ids:
        pl = default_list(db, pid)
        (db.query(PriceItem).filter(PriceItem.project_id == pid, PriceItem.price_list_id.is_(None))
         .update({PriceItem.price_list_id: pl.id}, synchronize_session=False))
        (db.query(ProjectMember).filter(ProjectMember.project_id == pid, ProjectMember.price_list_id.is_(None))
         .update({ProjectMember.price_list_id: pl.id}, synchronize_session=False))
    db.commit()
    return len(project_ids)


_M2_UNITS = {"m²", "m2"}


def entry_m2(entry) -> float:
    """A row's square metres for the m² totals: a plain row's m², or the quantity of a whole
    price-list item measured in m². Sub-parts (stages on the same m²), other units, hourly
    and % rows add nothing, so one floor is never counted several times."""
    if not entry.item_name:
        return _num(entry.area)
    unit = (entry.item_unit or "").strip().lower()
    if entry.item_kind == "qty" and entry.item_part == 0 and unit in _M2_UNITS:
        return _num(entry.quantity)
    return 0.0


def backfill_item_part(db: Session) -> int:
    """Startup: saved price-list rows learn whether their item was a sub-part. Rows whose
    item is gone stay unknown (not counted as m²). Running it again changes nothing."""
    from app.models.work_entry import WorkEntry

    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(4711003)"))
    rows = (db.query(WorkEntry.id, PriceItem.parent_id)
            .join(PriceItem, PriceItem.id == WorkEntry.price_item_id)
            .filter(WorkEntry.item_part.is_(None), WorkEntry.price_item_id.isnot(None)).all())
    for entry_id, parent_id in rows:
        db.query(WorkEntry).filter(WorkEntry.id == entry_id).update(
            {WorkEntry.item_part: 1 if parent_id else 0}, synchronize_session=False)
    db.commit()
    return len(rows)


def drop_member_prices(db: Session, user_id: int, project_ids: list[int]) -> None:
    """A worker left these projects: forget their own prices there (no commit)."""
    if project_ids:
        (db.query(PriceOverride).filter(PriceOverride.user_id == user_id,
                                        PriceOverride.project_id.in_(project_ids))
         .delete(synchronize_session=False))


def priced_fields(entry, project: Project | None, items: dict) -> dict:
    """The price columns for one incoming row (WorkEntryIn): snapshot + amount.

    An id that is not in this project's list is ignored (the row becomes a plain row).
    """
    empty = {"price_item_id": None, "base_item_id": None, "quantity": entry.quantity, "item_name": None,
             "item_kind": None, "item_unit": None, "unit_price": None, "amount": None, "item_part": None}
    item = items.get(entry.price_item_id) if entry.price_item_id else None
    if item is None:
        return empty

    qty = parse_quantity(entry.quantity)
    out = {**empty, "price_item_id": item.id, "item_name": item.name, "item_kind": item.kind,
           "item_part": 1 if getattr(item, "parent_id", None) else 0}

    if item.kind == "hourly":
        price = item.price if item.price is not None else (project.hour_price if project else None)
        out.update(item_unit="h", unit_price=price, quantity=None)
        hours = _num(entry.hours)
        out["amount"] = round(hours * price * overtime_factor(entry), 2) if price is not None and hours else None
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
    return (_num(entry.hours) * float(project.hour_price or 0) * overtime_factor(entry)
            + _num(entry.area) * float(project.m2_price or 0))


def plain_priced(entry, project: Project | None) -> bool:
    """A row without an item earns something only when a used measure has a price."""
    if project is None:
        return False
    return bool((_num(entry.hours) > 0 and project.hour_price) or (_num(entry.area) > 0 and project.m2_price))


def report_amount(report, project: Project | None) -> float:
    return round(sum(row_amount(e, project) for e in report.entries), 2)


def delete_price_items(db: Session, project_ids: list[int]) -> None:
    """Remove the price lists of projects being deleted: overrides, items (sub-parts
    first) and the lists themselves. No commit."""
    if not project_ids:
        return
    db.query(PriceOverride).filter(PriceOverride.project_id.in_(project_ids)).delete(synchronize_session=False)
    q = db.query(PriceItem).filter(PriceItem.project_id.in_(project_ids))
    q.filter(PriceItem.parent_id.isnot(None)).delete(synchronize_session=False)
    q.delete(synchronize_session=False)
    db.query(PriceList).filter(PriceList.project_id.in_(project_ids)).delete(synchronize_session=False)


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
