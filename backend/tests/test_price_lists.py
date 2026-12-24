"""Project price lists (hinnasto): parsing, editing, visibility, report amounts, stats, delete.

Every PDF here is synthetic (fpdf2): no real client document goes into the repository.
"""
from pathlib import Path

import pytest
from fpdf import FPDF

from app.services.price_pdf import parse_lines, parse_pdf, PriceListError
from tests.test_account import _login
from tests.test_firms import _firm, _join, _person, _uid

_FONT = str(Path(__file__).parent.parent / "app" / "fonts" / "DejaVuSans.ttf")


def _pdf(lines: list[str]) -> bytes:
    pdf = FPDF()
    pdf.add_page()
    pdf.add_font("DejaVu", fname=_FONT)
    pdf.set_font("DejaVu", size=10)
    for ln in lines:
        pdf.cell(0, 6, ln, new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def _blank_pdf() -> bytes:
    pdf = FPDF()
    pdf.add_page()
    pdf.rect(20, 20, 50, 50)  # a drawing, no text (like a scan)
    return bytes(pdf.output())


FAB_LIKE = [
    "Hinnakiri kergettevõtjatele",
    "1. VS5 vahesein 18,00 €/m²",
    "VS5 - XR66 karkass 5,55 €/m²",
    "VS5 - kips 2x 12,45 €/m²",
    "2. Lagi 22,50 €/m²",
    "3. Liistud 2,10 €/jm",
    "4. Uksed 35,00 €/tk",
    "5. Lisatööd tunnitööga 30,00 €/h",
    "6. Kõrgustöö lisa 15 % seina hinnale",
    "Märkused:",
    "Hinnad ilma käibemaksuta.",
    "Prügi viiakse konteinerisse.",
]
FI_FLAT = ["Hinnasto", "Kipsiseinä 32,50 €/m²", "Kynnys asennus 12 €/kpl", "Purku 45 €/h"]
PRICE_FIRST = ["18,00 m³ Betonivalu", "12,50 €/m² Tasoitus", "Tasoitus ??? 3,40"]
ODD_UNITS = ["Kuljetus 85,00 €/erä", "Raudoitus 1,20 eur/kg", "Telineet 1 234,50 € / vrk", "Loppusiivous 120,00 €"]


def _names(items):
    return [i["name"] for i in items]


def test_parser_fab_like_layout_keeps_structure_kinds_units_and_notes():
    out = parse_pdf(_pdf(FAB_LIKE))
    items = out["items"]
    assert [i["code"] for i in items] == ["1", "2", "3", "4", "5", "6"]
    vs5 = items[0]
    assert vs5["name"] == "VS5 vahesein" and vs5["price"] == 18.0 and vs5["unit"] == "m²" and vs5["kind"] == "qty"
    assert _names(vs5["children"]) == ["VS5 - XR66 karkass", "VS5 - kips 2x"]
    assert vs5["children"][0]["price"] == 5.55
    assert items[2]["unit"] == "jm" and items[3]["unit"] == "tk"
    assert items[4]["kind"] == "hourly" and items[4]["price"] == 30.0
    assert items[5]["kind"] == "pct" and items[5]["price"] == 15.0
    assert "käibemaksuta" in out["notes"] and "konteinerisse" in out["notes"]


def test_parser_flat_finnish_list():
    out = parse_pdf(_pdf(FI_FLAT))
    assert _names(out["items"]) == ["Kipsiseinä", "Kynnys asennus", "Purku"]
    assert all(not i["children"] for i in out["items"])
    assert [i["unit"] for i in out["items"][:2]] == ["m²", "kpl"]
    assert out["items"][2]["kind"] == "hourly" and out["items"][2]["price"] == 45.0
    assert out["notes"] is None


def test_parser_price_first_and_unreadable_line():
    out = parse_pdf(_pdf(PRICE_FIRST))
    by = {i["name"]: i for i in out["items"]}
    assert by["Betonivalu"]["price"] == 18.0 and by["Betonivalu"]["unit"] == "m³"
    assert by["Tasoitus"]["price"] == 12.5 and by["Tasoitus"]["unit"] == "m²"
    assert out["unparsed"] == ["Tasoitus ??? 3,40"]


def test_parser_odd_units_and_thousands():
    out = parse_pdf(_pdf(ODD_UNITS))
    by = {i["name"]: i for i in out["items"]}
    assert by["Kuljetus"]["unit"] == "erä" and by["Raudoitus"]["unit"] == "kg"
    assert by["Telineet"]["price"] == 1234.5 and by["Telineet"]["unit"] == "vrk"
    assert by["Loppusiivous"]["price"] == 120.0 and by["Loppusiivous"]["unit"] == ""


def test_parser_numbered_sub_items_and_lonely_heading():
    out = parse_lines(["1. Seinät", "1.1 Runko 4,00 €/m²", "1.2 Levytys 6,00 €/m²", "2. Katot ilman hintaa"])
    assert len(out["items"]) == 1 and len(out["items"][0]["children"]) == 2
    assert out["unparsed"] == ["2. Katot ilman hintaa"]


def test_parser_errors():
    with pytest.raises(PriceListError, match="no text"):
        parse_pdf(_blank_pdf())
    with pytest.raises(PriceListError, match="unreadable"):
        parse_pdf(b"%PDF-1.4 broken")


# ---------------------------------------------------------------------------- API

def _items_payload():
    return {"items": [
        {"code": "1", "name": "VS5", "kind": "qty", "unit": "m²", "price": 18, "children": [
            {"name": "VS5 - XR66", "kind": "qty", "unit": "m²", "price": 5.55}]},
        {"name": "Tuntityö", "kind": "hourly", "unit": "h", "price": None},
        {"name": "Kipsilisä", "kind": "pct", "unit": "m²", "price": 15},
    ], "notes": "  Hinnat alv 0 %  "}


def _ids(price_list):
    vs5 = price_list["items"][0]
    return vs5["id"], vs5["children"][0]["id"], price_list["items"][1]["id"], price_list["items"][2]["id"]


def test_import_and_save_own_project(client):
    h = _person(client, "pl1@example.com", role="light_entrepreneur")
    p = client.post("/api/projects", headers=h, json={"name": "FAB", "hour_price": 30}).json()
    url = f"/api/projects/{p['id']}/price-items"

    r = client.post(f"{url}/import", headers=h, files={"file": ("h.pdf", _pdf(FI_FLAT), "application/pdf")})
    assert r.status_code == 200 and len(r.json()["items"]) == 3
    # Nothing is saved by an import
    assert client.get(url, headers=h).json()["items"] == []
    bad = client.post(f"{url}/import", headers=h, files={"file": ("x.pdf", b"hello", "application/pdf")})
    assert bad.status_code == 400
    scan = client.post(f"{url}/import", headers=h, files={"file": ("s.pdf", _blank_pdf(), "application/pdf")})
    assert scan.status_code == 400 and scan.json()["detail"] == "PDF has no text"

    saved = client.put(url, headers=h, json=_items_payload()).json()
    assert saved["notes"] == "Hinnat alv 0 %" and saved["can_edit"] and saved["prices_visible"]
    assert saved["items"][2]["unit"] is None  # pct items have no unit of their own
    assert client.get("/api/projects", headers=h).json()[0]["price_item_count"] == 4

    # Saving again with ids keeps them; a missing item is removed
    payload = _items_payload()
    payload["items"][0]["id"] = saved["items"][0]["id"]
    payload["items"] = payload["items"][:2]
    again = client.put(url, headers=h, json=payload).json()
    assert again["items"][0]["id"] == saved["items"][0]["id"] and len(again["items"]) == 2

    # Other users see nothing
    other = _person(client, "pl1-other@example.com")
    assert client.get(url, headers=other).status_code == 404
    assert client.put(url, headers=other, json=_items_payload()).status_code == 404

    # Validation: one level of sub-parts only, bad kind refused
    deep = {"items": [{"name": "A", "children": [{"name": "B", "children": [{"name": "C"}]}]}]}
    assert client.put(url, headers=h, json=deep).status_code == 422
    assert client.put(url, headers=h, json={"items": [{"name": "A", "kind": "x"}]}).status_code == 422


def test_report_amounts_snapshot_and_stats(client):
    h = _person(client, "pl2@example.com", role="light_entrepreneur")
    p = client.post("/api/projects", headers=h, json={"name": "FAB", "hour_price": 30, "m2_price": 2}).json()
    url = f"/api/projects/{p['id']}/price-items"
    vs5, xr66, hourly, pct = _ids(client.put(url, headers=h, json=_items_payload()).json())

    entries = [
        {"day": "Ma", "hours": "8", "price_item_id": vs5, "quantity": "12"},
        {"day": "Ma", "hours": "", "price_item_id": xr66, "quantity": "5,0"},
        {"day": "Ti", "hours": "2", "price_item_id": hourly},
        {"day": "Ti", "hours": "1", "price_item_id": pct, "base_item_id": vs5, "quantity": "10"},
        {"day": "Ke", "hours": "3", "area": "4"},  # an old-style row: 3 × 30 + 4 × 2
    ]
    rep = client.post("/api/reports", headers=h, json={
        "week_number": 20, "year": 2026, "status": "saved", "project_id": p["id"], "entries": entries}).json()
    rows = rep["entries"]
    assert [r["amount"] for r in rows[:4]] == [216.0, 27.75, 60.0, 27.0]
    assert rows[0]["item_name"] == "VS5" and rows[0]["item_unit"] == "m²" and rows[0]["unit_price"] == 18
    assert rows[1]["quantity"] == "5"
    assert rows[2]["item_unit"] == "h" and rows[2]["unit_price"] == 30 and rows[2]["quantity"] is None
    assert rows[3]["item_unit"] == "m²" and rows[3]["base_item_id"] == vs5
    assert rows[4]["amount"] == 98.0 and rows[4]["item_name"] is None  # plain rows get their € too

    summary = client.get("/api/stats/summary", headers=h).json()
    assert summary["total_earnings"] == pytest.approx(216 + 27.75 + 60 + 27 + 98)

    # A later price change doesn't touch the saved report
    payload = _items_payload()
    payload["items"][0]["price"] = 99
    payload["items"][0]["id"] = vs5
    client.put(url, headers=h, json=payload)
    assert client.get(f"/api/reports/{rep['id']}", headers=h).json()["entries"][0]["amount"] == 216.0

    # Bad quantity refused; an item from another project is ignored
    assert client.post("/api/reports", headers=h, json={
        "week_number": 21, "year": 2026, "project_id": p["id"],
        "entries": [{"day": "Ma", "price_item_id": vs5, "quantity": "abc"}]}).status_code == 422
    q = client.post("/api/projects", headers=h, json={"name": "Toinen"}).json()
    r = client.post("/api/reports", headers=h, json={
        "week_number": 22, "year": 2026, "project_id": q["id"],
        "entries": [{"day": "Ma", "hours": "1", "price_item_id": vs5, "quantity": "3"}]}).json()
    assert r["entries"][0]["price_item_id"] is None and r["entries"][0]["amount"] is None

    pdf = client.get(f"/api/reports/{rep['id']}/pdf", headers=h)
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"

    # Deleting the project removes its price list
    client.delete(f"/api/reports/{rep['id']}", headers=h)
    assert client.delete(f"/api/projects/{p['id']}", headers=h).status_code in (200, 204)
    assert client.get(url, headers=h).status_code == 404


def test_copy_from_another_project(client):
    h = _person(client, "pl3@example.com", role="light_entrepreneur")
    a = client.post("/api/projects", headers=h, json={"name": "A"}).json()
    b = client.post("/api/projects", headers=h, json={"name": "B"}).json()
    client.put(f"/api/projects/{a['id']}/price-items", headers=h, json=_items_payload())
    draft = client.post(f"/api/projects/{b['id']}/price-items/copy-from/{a['id']}", headers=h).json()
    assert _names(draft["items"]) == ["VS5", "Tuntityö", "Kipsilisä"] and "id" not in draft["items"][0]
    assert draft["items"][0]["children"][0]["price"] == 5.55
    assert client.get(f"/api/projects/{b['id']}/price-items", headers=h).json()["items"] == []

    other = _person(client, "pl3-other@example.com", role="light_entrepreneur")
    mine = client.post("/api/projects", headers=other, json={"name": "C"}).json()
    assert client.post(f"/api/projects/{mine['id']}/price-items/copy-from/{a['id']}", headers=other).status_code == 404


def test_firm_project_prices_hidden_from_workers_until_shown(client):
    owner = _person(client, "pl4-owner@example.com", role="company")
    firm = _firm(client, owner, name="Hinta Oy", base=1840001)
    w = _person(client, "pl4-w@example.com")
    _join(client, owner, firm, w, "pl4-w@example.com")
    proj = client.post(f"/api/firms/{firm['id']}/projects", headers=owner, json={"name": "Työmaa", "hour_price": 40}).json()
    client.put(f"/api/firms/{firm['id']}/projects/{proj['id']}/members", headers=owner, json={"user_ids": [_uid(client, w)]})
    url = f"/api/projects/{proj['id']}/price-items"
    saved = client.put(url, headers=owner, json=_items_payload()).json()
    vs5, *_ = _ids(saved)
    # A worker sees no items until the company puts them on a list
    assert client.get(url, headers=w).json()["items"] == []
    client.put(f"/api/projects/{proj['id']}/price-workers/{_uid(client, w)}", headers=owner,
               json={"price_list_id": saved["list"]["id"]})

    seen = client.get(url, headers=w).json()
    assert seen["can_edit"] is False and seen["prices_visible"] is False and seen["is_firm"] is True
    assert seen["items"][0]["price"] is None and seen["items"][0]["name"] == "VS5" and seen["hour_price"] is None
    assert client.put(url, headers=w, json=_items_payload()).status_code == 404

    rep = client.post("/api/reports", headers=w, json={
        "week_number": 30, "year": 2026, "status": "saved", "project_id": proj["id"],
        "entries": [{"day": "Ma", "hours": "8", "price_item_id": vs5, "quantity": "10"}]}).json()
    assert rep["entries"][0]["item_name"] == "VS5" and rep["entries"][0]["amount"] is None
    assert rep["entries"][0]["unit_price"] is None
    assert client.get("/api/stats/summary", headers=w).json()["total_earnings"] == 0

    # The owner sees the amount in the firm's view
    client.post(f"/api/reports/{rep['id']}/submit", headers=w)
    detail = client.get(f"/api/firms/{firm['id']}/reports/{rep['id']}", headers=owner).json()
    assert detail["entries"][0]["amount"] == 180.0 and detail["amount"] == 180.0

    # Switched on: the worker sees prices
    payload = _items_payload()
    payload["show_prices"] = True
    payload["items"][0]["id"] = vs5
    client.put(url, headers=owner, json=payload)
    assert client.get(url, headers=w).json()["items"][0]["price"] == 18
    assert client.get(f"/api/reports/{rep['id']}", headers=w).json()["entries"][0]["amount"] == 180.0
    assert client.get("/api/stats/summary", headers=w).json()["total_earnings"] == 180.0


def test_main_contractor_never_sees_subcontractor_prices(client):
    main_h = _person(client, "pl5-main@example.com", role="company")
    main = _firm(client, main_h, name="Pää Oy", base=1850001)
    sub_h = _person(client, "pl5-sub@example.com", role="self_employed")
    sub = _firm(client, sub_h, name="Ali Tmi", base=1860001)
    w = _person(client, "pl5-w@example.com")
    _join(client, sub_h, sub, w, "pl5-w@example.com")
    site = client.post(f"/api/firms/{main['id']}/projects", headers=main_h, json={"name": "Halli"}).json()
    link = client.post(f"/api/firms/{main['id']}/projects/{site['id']}/subcontractors", headers=main_h,
                       json={"business_id": sub["business_id"]}).json()
    child = client.post(f"/api/firms/{sub['id']}/sites/{link['link_id']}/accept", headers=sub_h).json()["child_project_id"]
    client.put(f"/api/firms/{sub['id']}/projects/{child}/members", headers=sub_h, json={"user_ids": [_uid(client, w)]})
    payload = _items_payload()
    payload["show_prices"] = True
    saved = client.put(f"/api/projects/{child}/price-items", headers=sub_h, json=payload).json()
    vs5, *_ = _ids(saved)
    client.put(f"/api/projects/{child}/price-workers/{_uid(client, w)}", headers=sub_h,
               json={"price_list_id": saved["list"]["id"]})

    rep = client.post("/api/reports", headers=w, json={
        "week_number": 31, "year": 2026, "status": "saved", "project_id": child,
        "entries": [{"day": "Ma", "hours": "8", "price_item_id": vs5, "quantity": "10"}]}).json()
    client.post(f"/api/reports/{rep['id']}/submit", headers=w)
    client.post(f"/api/firms/{sub['id']}/reports/{rep['id']}/approve", headers=sub_h)
    client.post(f"/api/firms/{sub['id']}/reports/{rep['id']}/forward", headers=sub_h)

    inc = client.get(f"/api/firms/{main['id']}/incoming", headers=main_h).json()["items"][0]
    assert inc["amount"] is None
    detail = client.get(f"/api/firms/{main['id']}/incoming/{rep['id']}", headers=main_h).json()
    assert detail["amount"] is None and detail["entries"][0]["item_name"] == "VS5"
    assert detail["entries"][0]["amount"] is None and detail["entries"][0]["unit_price"] is None
    # The main contractor can't open the subcontractor's price list
    assert client.get(f"/api/projects/{child}/price-items", headers=main_h).status_code == 404
    pdf = client.get(f"/api/firms/{main['id']}/incoming/{rep['id']}/pdf", headers=main_h)
    assert pdf.status_code == 200



def test_description_row_in_a_priced_project(client):
    """'Oma kuvaus': a plain row with the worker's description, paid by hours and m² as before."""
    h = _person(client, "pl6@example.com", role="light_entrepreneur")
    p = client.post("/api/projects", headers=h, json={"name": "Oma", "hour_price": 25, "m2_price": 2}).json()
    client.put(f"/api/projects/{p['id']}/price-items", headers=h, json=_items_payload())
    rep = client.post("/api/reports", headers=h, json={
        "week_number": 40, "year": 2026, "status": "saved", "project_id": p["id"], "entries": [
            {"day": "Ma", "hours": "8", "area": "5", "description": "Lisäreiät ilmanvaihdolle"},
        ]}).json()
    e = rep["entries"][0]
    assert e["description"] == "Lisäreiät ilmanvaihdolle" and e["item_name"] is None and e["amount"] == 210.0
    assert client.get("/api/stats/summary", headers=h).json()["total_earnings"] == 8 * 25 + 5 * 2
    pdf = client.get(f"/api/reports/{rep['id']}/pdf", headers=h)
    assert pdf.status_code == 200
