"""A firm's chosen reports as one ZIP: a PDF per report and yhteenveto.csv.

The CSV is for payroll and Excel: UTF-8 with a BOM, ";" between fields and decimal
commas, so a Finnish Excel opens it as columns.
"""
from __future__ import annotations

import csv
import io
import re
import unicodedata
import zipfile

STATUS_FI = {"submitted": "Odottaa hyväksyntää", "approved": "Hyväksytty", "returned": "Palautettu"}


def safe_name(text: str | None, limit: int = 40) -> str:
    """ASCII letters, digits, "-" and "_" only (ä -> a): a file name every system takes."""
    plain = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    plain = re.sub(r"[^A-Za-z0-9_-]+", "-", plain).strip("-_")
    return plain[:limit].strip("-_")


def _dec(value, digits: int = 2) -> str:
    return f"{float(value or 0):.{digits}f}".replace(".", ",")


def pdf_name(row: dict) -> str:
    r = row["report"]
    parts = [f"vk{r.week_number}", str(r.year), safe_name(row["worker"]), safe_name(row["project"])]
    return "_".join(p for p in parts if p) + ".pdf"


def summary_csv(rows: list[dict], *, priced: bool) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", lineterminator="\r\n")
    head = ["Viikko", "Vuosi", "Tekijä", "Projekti", "Tila", "Tunnit", "Ylityötunnit", "m²"]
    w.writerow(head + (["€"] if priced else []))
    tot = {"hours": 0.0, "overtime": 0.0, "area": 0.0, "amount": 0.0}
    for row in rows:
        r = row["report"]
        for k in tot:
            tot[k] += float(row.get(k) or 0)
        line = [r.week_number, r.year, row["worker"], row["project"], STATUS_FI.get(r.review_status, r.review_status or ""),
                _dec(row["hours"]), _dec(row["overtime"]), _dec(row["area"])]
        w.writerow(line + ([_dec(row["amount"])] if priced else []))
    total = ["Yhteensä", "", "", "", "", _dec(tot["hours"]), _dec(tot["overtime"]), _dec(tot["area"])]
    w.writerow(total + ([_dec(tot["amount"])] if priced else []))
    return ("﻿" + buf.getvalue()).encode("utf-8")


def build_archive(rows: list[dict], *, priced: bool) -> bytes:
    out = io.BytesIO()
    used: set[str] = set()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for row in rows:
            name = pdf_name(row)
            stem, n = name[:-4], 2
            while name in used:  # two reports with the same week, worker and project
                name, n = f"{stem}_{n}.pdf", n + 1
            used.add(name)
            z.writestr(name, row["pdf"])
        z.writestr("yhteenveto.csv", summary_csv(rows, priced=priced))
    return out.getvalue()
