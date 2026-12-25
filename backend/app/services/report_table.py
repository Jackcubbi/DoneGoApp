"""The report's universal table: the same rows with or without prices.

Columns: Päivä | Tunnit | Määrä | Työalue | Työvaihe / Nimike, and with prices
à-hinta | Summa. Price list rows use their saved snapshot; other rows (work code,
description) are paid by hours × hour price + m² × m² price of the project.
"""
from __future__ import annotations

from app.models.project import Project
from app.services.hours import format_hm, parse_hours
from app.services.report_columns import resolve_columns
from app.services.pricing import entry_m2, plain_priced, row_amount

DAYS = ["Ma", "Ti", "Ke", "To", "Pe", "La", "Su"]


def fmt_qty(value) -> str:
    try:
        q = float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return str(value or "")
    return (f"{q:.3f}".rstrip("0").rstrip(".")).replace(".", ",")


def fmt_eur(value: float) -> str:
    return f"{value:,.2f}".replace(",", " ").replace(".", ",") + " €"


def _hours(entry) -> float | None:
    try:
        return parse_hours(entry.hours)
    except ValueError:
        return None


def _num(value) -> float:
    try:
        return float(str(value).replace(",", ".")) if value not in (None, "") else 0.0
    except (TypeError, ValueError):
        return 0.0


def is_blank(entry) -> bool:
    return not (entry.hours or entry.area or entry.objects or entry.description
                or entry.work_code or entry.item_name)


def _item_unit_price(entry) -> str:
    price = entry.unit_price
    if price is None:
        return "-"
    if entry.item_kind == "hourly":
        return f"{fmt_eur(price)}/t"
    if entry.item_kind == "pct":
        return f"{fmt_qty(price)} %"
    return f"{fmt_eur(price)}/{entry.item_unit}" if entry.item_unit else fmt_eur(price)


def _plain_unit_price(entry, project: Project | None) -> str:
    parts = []
    if project is not None:
        if (_hours(entry) or 0) > 0 and project.hour_price:
            parts.append(f"{fmt_eur(project.hour_price)}/t")
        if _num(entry.area) > 0 and project.m2_price:
            parts.append(f"{fmt_eur(project.m2_price)}/m²")
    return " · ".join(parts) or "-"


def row_cells(entry, project: Project | None, wc_map: dict[int, str]) -> dict:
    h = _hours(entry)
    if h is None:
        hours = entry.hours or "-"
    else:
        hours = format_hm(h) if h else "-"
    objects = getattr(entry, "objects_fi", None) or entry.objects or "-"
    if entry.item_name:
        qty = f"{fmt_qty(entry.quantity)} {entry.item_unit or ''}".strip() if entry.quantity else "-"
        phase = entry.item_name
        if entry.item_kind == "pct" and entry.unit_price is not None:
            phase = f"{entry.item_name} ({fmt_qty(entry.unit_price)} %)"
        unit_price = _item_unit_price(entry)
        amount = float(entry.amount) if entry.amount is not None else None
    else:
        qty = f"{fmt_qty(entry.area)} m²" if _num(entry.area) > 0 else (entry.area or "-")
        if entry.work_code:
            # The code's name explains the work to the client; the number is only the
            # author's own shortcut (shown only if the code has no name any more)
            phase = wc_map.get(entry.work_code) or str(entry.work_code)
        else:
            phase = entry.description or "-"
        unit_price = _plain_unit_price(entry, project)
        amount = round(row_amount(entry, project), 2) if plain_priced(entry, project) else None
    return {"hours": hours, "qty": qty, "objects": objects, "phase": phase,
            "unit_price": unit_price, "amount": amount, "overtime": entry.overtime if h else None,
            "_h": h or 0}


def report_table(report, project: Project | None, wc_map: dict[int, str], *, priced: bool) -> dict:
    """Rows per day (a day without work gets one empty row) and the week's totals."""
    by_day: dict[str, list] = {d: [] for d in DAYS}
    for e in report.entries:
        if e.day in by_day and not is_blank(e):
            by_day[e.day].append(e)

    days, total_h, total_eur, total_m2 = [], 0.0, 0.0, 0.0
    overtime: dict[int, float] = {}  # premium % → hours
    for day in DAYS:
        rows = []
        for e in by_day[day]:
            cells = row_cells(e, project, wc_map)
            h = cells.pop("_h")
            total_h += h
            if cells["overtime"]:
                overtime[cells["overtime"]] = overtime.get(cells["overtime"], 0.0) + h
            total_m2 += entry_m2(e)  # plain m² and whole m² items, not sub-parts
            total_eur += cells["amount"] or 0
            if not priced:
                cells["unit_price"] = cells["amount"] = None
            rows.append(cells)
        days.append({"day": day, "rows": rows})
    # Määrä is shown only when some row has a quantity (m² or a price-list unit)
    has_qty = any(r["qty"] != "-" for d in days for r in d["rows"])
    return {"days": days, "hours": round(total_h, 4), "has_qty": has_qty, "m2": round(total_m2, 3),
            "columns": resolve_columns(getattr(report, "columns", None), report.entries),
            "overtime": {k: round(v, 4) for k, v in sorted(overtime.items())},
            "amount": round(total_eur, 2) if priced else None}
