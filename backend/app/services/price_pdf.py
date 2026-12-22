"""Read a price list (hinnasto) out of a PDF.

Every project has its own price document: item names, prices, units, language and
layout all differ. This parser is therefore generic and best effort. It never
assumes one document's words or codes; the user reviews and edits everything it
finds before saving, and every line that looks like a price but could not be read
is returned in `unparsed`, so nothing goes missing silently.
"""
from __future__ import annotations

import io
import re

MAX_PAGES = 30
MAX_ITEMS = 1000


class PriceListError(ValueError):
    """The PDF can't be read as a price list (corrupt, encrypted, no text)."""


# A price: "12,34", "12.34", "1 234,50", "18"
_NUM = r"\d{1,3}(?:[   ]\d{3})+(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?"
_CUR = r"(?:€|eur(?:o|oa)?\b)"
# A unit as written in the document: starts with a letter, short ("m²", "jm", "tk", "erä", "tek.m")
_UNIT = r"[^\W\d_][\w²³.]{0,9}"

_PATTERNS = [
    # "Kipsiseinä 32,50 €/m²", "VS5 - XR66 5,55 € / m²", "Asennus 12 eur/kpl"
    re.compile(rf"^(?P<name>.+?)\s+(?P<price>{_NUM})\s*{_CUR}\s*/\s*(?P<unit>{_UNIT})$", re.I),
    # "Kipsiseinä € 32,50 / m²"
    re.compile(rf"^(?P<name>.+?)\s+{_CUR}\s*(?P<price>{_NUM})\s*/\s*(?P<unit>{_UNIT})$", re.I),
    # "Kipsiseinä 32,50 / m²" (no currency sign, but a slash and a unit)
    re.compile(rf"^(?P<name>.+?)\s+(?P<price>{_NUM})\s*/\s*(?P<unit>{_UNIT})$", re.I),
    # Price first: "18,00 €/m³ Betonivalu", "18,00 m³ Betonivalu"
    re.compile(rf"^(?P<price>\d+[.,]\d{{1,2}})\s*(?:{_CUR})?\s*/?\s*(?P<unit>{_UNIT})\s+(?P<name>.+)$", re.I),
    # Unit in its own column before the price: "Betonivalu m³ 18,00 €"
    re.compile(rf"^(?P<name>.+?)\s+(?P<unit>{_UNIT})\s+(?P<price>\d+[.,]\d{{1,2}})\s*(?:{_CUR})?$", re.I),
    # A price with a currency but no unit: "Siivous 120,00 €" (the user fills in the unit)
    re.compile(rf"^(?P<name>.+?)\s+(?P<price>{_NUM})\s*{_CUR}$", re.I),
]
_PCT = re.compile(r"^(?P<name>.+?)\s+(?P<pct>\d{1,3}(?:[.,]\d{1,2})?)\s*%(?P<rest>.*)$")

# Words that mean "paid by the hour" in the languages the app supports; extend freely
HOURLY_WORDS = (
    "tuntityö", "tuntiveloit", "tuntihinta", "tunnitöö", "tunnihind",
    "hourly", "per hour", "hour work", "почасов", "stundu darb", "pēc stundām",
)
_HOURLY_UNITS = {"h", "t", "tunti", "tunnit", "tund", "hour", "hours", "hr", "ч", "час", "st", "stunda"}

_NOTES = re.compile(
    r"^(huomautukset|huomioitavaa|lisätiedot|märkused|notes|remarks|примечани[ея]|piezīmes)\b[:.]?\s*(?P<rest>.*)$",
    re.I,
)
# "1. ", "2.1. ", "3) ", "A) " at the start of a line
_NUMBERING = re.compile(r"^(?P<num>\d{1,3}(?:\.\d{1,3})*|[A-Za-z])[.)]\s+(?P<rest>.+)$")
# "2.1 " (no closing dot): could also be a price ("12.50 m² …"), so only used when the rest has its own price
_DOTTED = re.compile(r"^(?P<num>\d{1,3}(?:\.\d{1,2})+)\s+(?P<rest>.+)$")


def _numbering(line: str):
    m = _NUMBERING.match(line)
    if m:
        return m
    m = _DOTTED.match(line)
    if m and parse_line(m.group("rest")) is not None:
        return m
    return None
_PAGE_NO = re.compile(r"^(?:sivu|page|lk|страница)?\s*\d{1,3}(?:\s*/\s*\d{1,3})?$", re.I)
_PRICE_ONLY = re.compile(
    rf"^(?:{_CUR}\s*)?(?:{_NUM})\s*(?:{_CUR})?\s*(?:/\s*{_UNIT})?$|^(?:{_NUM})\s*{_CUR}?\s*/\s*{_UNIT}$", re.I
)
# Looks like it carries a price: a currency, a percentage or a decimal amount
_PRICE_HINT = re.compile(rf"{_CUR}|%|\d+,\d{{2}}\b", re.I)


def _to_number(text: str) -> float:
    return float(re.sub(r"[   ]", "", text).replace(",", "."))


def _tidy_unit(unit: str) -> str:
    u = unit.strip().rstrip(".")
    low = u.lower()
    if low == "m2":
        return "m²"
    if low == "m3":
        return "m³"
    return u


def _is_hourly_text(text: str) -> bool:
    low = text.lower()
    return any(w in low for w in HOURLY_WORDS)


def _strip_hourly_words(text: str) -> str:
    out = text
    for w in HOURLY_WORDS:
        out = re.sub(rf"\s*\b{re.escape(w)}\w*", "", out, flags=re.I)
    return out.strip(" -–:,")


def _main_prefix(name: str) -> str:
    """The leading code of a main item: "VS8 / VS16 (2×KH, …)" -> "VS8 / VS16"."""
    return re.split(r"\s+[(–-]|\s*[(:]", name, maxsplit=1)[0].strip()


def parse_line(line: str) -> dict | None:
    """One text line -> an item {name, kind, unit, price}, or None if it has no price."""
    for pat in _PATTERNS:
        m = pat.match(line)
        if not m:
            continue
        name = m.group("name").strip(" -–:")
        unit = _tidy_unit(m.groupdict().get("unit") or "")
        if not name or not re.search(r"[^\W\d_]", name):
            continue
        price = _to_number(m.group("price"))
        if unit.lower() in _HOURLY_UNITS or _is_hourly_text(name):
            return {"name": _strip_hourly_words(name) or name, "kind": "hourly", "unit": "h", "price": price}
        return {"name": name, "kind": "qty", "unit": unit, "price": price}
    m = _PCT.match(line)
    if m and re.search(r"[^\W\d_]", m.group("name")):
        name = (m.group("name") + " " + m.group("rest")).strip(" -–:")
        return {"name": name, "kind": "pct", "unit": "", "price": _to_number(m.group("pct"))}
    if _is_hourly_text(line):
        name = _strip_hourly_words(line)
        if name and re.search(r"[^\W\d_]", name):
            return {"name": name, "kind": "hourly", "unit": "h", "price": None}
    return None


def _is_price_only(line: str) -> bool:
    """A line holding just a price (a table cell): "18,00 € / m²", "€ 12", "15 %", "Tunnitööga"."""
    if _PRICE_ONLY.match(line) or re.match(r"^\d{1,3}(?:[.,]\d{1,2})?\s*%$", line):
        return True
    return _is_hourly_text(line) and not re.search(r"[^\W\d_]", _strip_hourly_words(line))


def _merge_cells(lines: list[str]) -> list[str]:
    """Join a price that sits on its own line to the name line before it.

    Many PDFs are tables: text extraction then puts each cell on its own line.
    """
    out: list[str] = []
    for line in lines:
        prev = _numbering(out[-1]) if out else None
        prev_body = prev.group("rest") if prev else (out[-1] if out else "")
        if out and _is_price_only(line) and parse_line(prev_body) is None \
                and not _is_price_only(out[-1]):
            out[-1] = f"{out[-1]} {line}"
        else:
            out.append(line)
    return out


def parse_lines(lines: list[str]) -> dict:
    """Text lines -> {"items": [...main items with "children"], "notes": str|None, "unparsed": [...]}."""
    rows: list[dict] = []          # flat, in order; each knows whether it was numbered
    unparsed: list[str] = []
    notes: list[str] = []
    in_notes = False

    cleaned = [" ".join(raw.split()) for raw in lines]
    cleaned = [ln for ln in cleaned if ln and not _PAGE_NO.match(ln)]
    # Notes are not merged with prices; split them off first
    for i, ln in enumerate(cleaned):
        if _NOTES.match(ln):
            cleaned = _merge_cells(cleaned[:i]) + cleaned[i:]
            break
    else:
        cleaned = _merge_cells(cleaned)

    for raw in cleaned:
        line = " ".join(raw.split())
        if not line or _PAGE_NO.match(line):
            continue
        if in_notes:
            notes.append(line)
            continue
        nm = _NOTES.match(line)
        if nm:
            in_notes = True
            if nm.group("rest"):
                notes.append(nm.group("rest"))
            continue

        code = None
        body = line
        num = _numbering(line)
        if num:
            code, body = num.group("num"), num.group("rest")

        item = parse_line(body)
        if item is None:
            if num and re.search(r"[^\W\d_]{3,}", body):
                # A numbered line without a price: a group heading (kept only if it gets sub-parts)
                rows.append({"code": code, "name": body.strip(" -–:"), "kind": "qty", "unit": "",
                             "price": None, "numbered": True, "heading": True, "raw": line})
            elif _PRICE_HINT.search(line):
                unparsed.append(line)
            continue
        rows.append({**item, "code": code, "numbered": bool(num), "heading": False, "raw": line})

    numbered_count = sum(1 for r in rows if r["numbered"])
    items: list[dict] = []
    current: dict | None = None
    for r in rows:
        node = {k: r[k] for k in ("code", "name", "kind", "unit", "price")}
        node["children"] = []
        is_sub = False
        if current is not None and not r["numbered"]:
            prefix = _main_prefix(current["name"])
            repeats_code = bool(prefix) and re.match(rf"^{re.escape(prefix)}\s*[-–]\s*\S", r["name"])
            # In a numbered list, the unnumbered lines after a main item belong to it
            is_sub = bool(repeats_code) or numbered_count >= 2
        elif current is not None and r["numbered"] and current.get("code") and r["code"]:
            # "1.1" under "1"
            is_sub = r["code"].startswith(current["code"] + ".")
        if is_sub:
            # The name stays as written ("VS5 - XR66 …"): a report row makes sense on its own
            current["children"].append(node)
            continue
        node["_heading"] = r["heading"]
        node["_raw"] = r["raw"]
        items.append(node)
        current = node

    result: list[dict] = []
    for it in items:
        heading, raw = it.pop("_heading", False), it.pop("_raw", "")
        if heading and not it["children"]:
            unparsed.append(raw)  # a heading with nothing under it: let the user decide
            continue
        result.append(it)
        if sum(1 + len(x["children"]) for x in result) > MAX_ITEMS:
            break

    return {"items": result, "notes": "\n".join(notes).strip() or None, "unparsed": unparsed}


def extract_lines(data: bytes) -> list[str]:
    from pypdf import PdfReader  # imported here: only needed for an import

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise PriceListError("encrypted")
        if len(reader.pages) > MAX_PAGES:
            raise PriceListError("too many pages")
        text = "\n".join((page.extract_text() or "") for page in reader.pages)
    except PriceListError:
        raise
    except Exception as e:  # pypdf raises many kinds for a broken file
        raise PriceListError("unreadable") from e
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        raise PriceListError("no text")
    return lines


def parse_pdf(data: bytes) -> dict:
    return parse_lines(extract_lines(data))
