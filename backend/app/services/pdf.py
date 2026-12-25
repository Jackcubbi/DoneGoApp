from datetime import date, timedelta
from pathlib import Path

from fpdf import FPDF

from app.models.weekly_report import WeeklyReport
from app.models.user import User
from app.services.hours import format_hm
from app.services.report_table import fmt_eur, fmt_qty, report_table

DAYS = ["Ma", "Ti", "Ke", "To", "Pe", "La", "Su"]
ROW_H = 7   # mm – compact enough to fit 14+ rows on one A4 page

_FONTS_DIR = Path(__file__).parent.parent / "fonts"
_FONT_REGULAR = str(_FONTS_DIR / "DejaVuSans.ttf")


def _make_pdf() -> FPDF:
    """Return a pre-configured FPDF instance with DejaVu Sans loaded."""
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.add_font("DejaVu", style="",  fname=_FONT_REGULAR)
    pdf.add_font("DejaVu", style="B", fname=_FONT_REGULAR)
    pdf.add_font("DejaVu", style="I", fname=_FONT_REGULAR)
    return pdf


def _set_font(pdf: FPDF, style: str = "", size: int = 8) -> None:
    pdf.set_font("DejaVu", style=style, size=size)


def _week_dates(week: int, year: int) -> dict[str, str]:
    jan4 = date(year, 1, 4)
    monday = jan4 - timedelta(days=jan4.weekday()) + timedelta(weeks=week - 1)
    return {DAYS[i]: (monday + timedelta(days=i)).strftime("%d.%m") for i in range(7)}


def _meta_row(pdf: FPDF, label: str, value: str, usable: float) -> None:
    _set_font(pdf, "B", 8)
    pdf.cell(36, 4.5, label + ":", new_x="RIGHT", new_y="TOP")
    _set_font(pdf, "", 8)
    pdf.cell(usable - 36, 4.5, value, new_x="LMARGIN", new_y="NEXT")


def _fit(pdf: FPDF, text: str, width: float) -> str:
    """Shorten text with "…" so it fits a cell of `width` mm in the current font."""
    text = str(text)
    if pdf.get_string_width(text) <= width - 2:
        return text
    while text and pdf.get_string_width(text + "…") > width - 2:
        text = text[:-1]
    return text.rstrip() + "…"


def generate_report_pdf(
    report: WeeklyReport, work_code_map: dict[int, str], user: User, show_prices: bool = True,
    project=None,
) -> bytes:
    """`project`: the report's project as its author is paid on it (services.pricing.rated_project)."""
    pdf = _make_pdf()
    pdf.set_margins(14, 14, 14)
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    usable = pdf.w - pdf.l_margin - pdf.r_margin   # ~182 mm
    DAY_W = 18 if show_prices else 22
    if show_prices:
        # Päivä | Tunnit | Määrä | Työalue | Työvaihe / Nimike | à-hinta | Summa
        col_w = [DAY_W, 20, 18, 28, usable - DAY_W - 20 - 18 - 28 - 34 - 22, 34, 22]
    else:
        col_w = [DAY_W, 19, 22, 48, usable - DAY_W - 89]
    keys = ["day", "hours", "qty", "objects", "phase"] + (["unit_price", "amount"] if show_prices else [])

    dates = _week_dates(report.week_number, report.year)

    # ── Title ──────────────────────────────────────────────────
    _set_font(pdf, "B", 12)
    pdf.cell(0, 7, f"VIIKKORAPORTTI - VIIKKO {report.week_number} / {report.year}", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    # ── Meta block ─────────────────────────────────────────────
    _meta_row(pdf, "Tyontekija", f"{user.name} {user.surname}", usable)

    p = project if project is not None else report.project
    if p:
        name_str = p.name or ""
        if p.project_code:
            name_str = f"{p.project_code} - {name_str}"
        _meta_row(pdf, "Projekti", name_str, usable)
        if p.address:
            _meta_row(pdf, "Osoite", p.address, usable)
        if p.general_company:
            _meta_row(pdf, "Paaurakoitsija", p.general_company, usable)
        if p.employer:
            _meta_row(pdf, "Tyonantaja", p.employer, usable)

    pdf.ln(3)

    # ── Table header ───────────────────────────────────────────
    headers = ["Päivä", "Tunnit", "Määrä", "Työalue", "Työvaihe / Nimike"]
    if show_prices:
        headers += ["à-hinta", "Summa"]
    table = report_table(report, p, work_code_map, priced=show_prices)
    has_qty = table["has_qty"]
    cols = table["columns"]

    def drop(key: str, to: str) -> None:  # a column the report doesn't use gives its width away
        i = keys.index(key)
        col_w[keys.index(to)] += col_w[i]
        del col_w[i], headers[i], keys[i]

    if not has_qty:  # no m² or item quantities this week: Määrä's width goes to Työvaihe
        drop("qty", "phase" if "item" in cols else "objects")
    if "item" not in cols:
        drop("phase", "objects")
    if "hours" not in cols:
        drop("hours", "objects")
    money_from = len(col_w) - 2 if show_prices else len(col_w)  # right-aligned € columns
    _set_font(pdf, "B", 8)
    pdf.set_fill_color(44, 62, 80)
    pdf.set_text_color(255, 255, 255)
    for i, (w, h) in enumerate(zip(col_w, headers)):
        pdf.cell(w, 6, h, border=1, fill=True, align="R" if i >= money_from else "L")
    pdf.ln()

    # ── Data rows (one universal table: see services/report_table.py) ──
    row_num = 0
    for day_block in table["days"]:
        day = day_block["day"]
        rows = day_block["rows"] or [None]
        n = len(rows)

        for sub_idx, cells in enumerate(rows):
            is_first = sub_idx == 0
            is_last  = sub_idx == n - 1
            fill = row_num % 2 == 1

            pdf.set_fill_color(248, 249, 250)
            pdf.set_text_color(0, 0, 0)

            x0, y0 = pdf.get_x(), pdf.get_y()

            # ── Day column border box ──
            if n == 1:
                day_border = 1          # all four sides
            elif is_first:
                day_border = "LTR"      # no bottom – merged visually with rows below
            elif is_last:
                day_border = "LBR"      # no top
            else:
                day_border = "LR"       # no top/bottom

            _set_font(pdf, "", 8)
            pdf.cell(DAY_W, ROW_H, "", border=day_border, fill=fill)
            pdf.set_xy(x0 + DAY_W, y0)   # advance X past day col, keep Y

            # ── Overlay day name + date on first sub-row only ──
            if is_first:
                pdf.set_xy(x0 + 1.5, y0 + 0.5)
                _set_font(pdf, "B", 7)
                pdf.set_text_color(0, 0, 0)
                pdf.cell(DAY_W - 3, 3, day)

                pdf.set_xy(x0 + 1.5, y0 + 3.5)
                _set_font(pdf, "", 6)
                pdf.set_text_color(120, 120, 120)
                pdf.cell(DAY_W - 3, 3, dates[day])
                pdf.set_text_color(0, 0, 0)

                pdf.set_xy(x0 + DAY_W, y0)  # restore cursor for data cells

            # ── Data cells ──
            if cells:
                cells = dict(cells)
                if cells["overtime"]:  # the hours column is too narrow for the premium
                    ot = cells["overtime"]
                    if "phase" in keys:
                        phase = cells["phase"]
                        cells["phase"] = f"{phase} (ylityö +{ot} %)" if phase != "-" else f"Ylityö +{ot} %"
                    else:
                        cells["hours"] = f"{cells['hours']} +{ot} %"
                if show_prices:
                    cells["amount"] = fmt_eur(cells["amount"]) if cells["amount"] is not None else "-"
                values = [cells[k] for k in keys[1:]]
            else:
                values = ["-"] * (len(col_w) - 1)

            _set_font(pdf, "", 8)
            for i, (w, v) in enumerate(zip(col_w[1:], values), start=1):
                pdf.cell(w, ROW_H, _fit(pdf, v, w), border=1, fill=fill, align="R" if i >= money_from else "L")
            pdf.ln()
            row_num += 1

    # ── Summary row ──────────────────────────────────────────────────
    _set_font(pdf, "B", 8)
    pdf.set_fill_color(220, 228, 237)
    pdf.set_text_color(0, 0, 0)
    sums = {"day": "Yhteensä", "hours": format_hm(table["hours"]),
            "qty": f"{fmt_qty(table['m2'])} m²" if table["m2"] else "",
            "amount": fmt_eur(table["amount"] or 0) if show_prices else ""}
    totals = [sums.get(k, "") for k in keys]
    for i, (w, v) in enumerate(zip(col_w, totals)):
        pdf.cell(w, 6, _fit(pdf, v, w), border=1, fill=True, align="R" if i >= money_from else "L")
    pdf.ln()
    if table["overtime"]:
        # Hours with a premium, per rate: included in the hours above (for payroll)
        pdf.ln(1.5)
        _set_font(pdf, "", 8)
        parts = [f"+{rate} %: {format_hm(h)}" for rate, h in table["overtime"].items()]
        pdf.cell(0, 5, "Ylityö (sisältyy tunteihin) · " + " · ".join(parts))
        pdf.ln()

    # ── Footer ────────────────────────────────────────────────────
    pdf.set_auto_page_break(auto=False)
    pdf.set_y(-14)
    _set_font(pdf, "I", 7)
    pdf.set_text_color(160, 160, 160)
    pdf.cell(0, 5, "DoneGo / Urakka Work Tracker", align="R")

    return bytes(pdf.output())
