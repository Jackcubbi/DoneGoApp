"""The universal report table: the same rows with or without prices (screen data and PDF)."""
import io

from pypdf import PdfReader

from app.services.report_table import report_table
from tests.test_firms import _firm, _join, _person, _uid
from tests.test_price_lists import _ids, _items_payload


def _pdf_text(content: bytes) -> str:
    return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(content)).pages)


def _mixed_report(client, h, project_id, vs5, hourly, pct, code):
    return client.post("/api/reports", headers=h, json={
        "week_number": 12, "year": 2026, "status": "saved", "project_id": project_id, "entries": [
            {"day": "Ma", "hours": "8", "price_item_id": vs5, "quantity": "12", "objects": "A-rappu"},
            {"day": "Ma", "hours": "4", "area": "3", "work_code": code},
            {"day": "Ti", "hours": "2", "price_item_id": hourly},
            {"day": "Ti", "hours": "1", "price_item_id": pct, "base_item_id": vs5, "quantity": "10"},
            {"day": "Ke", "hours": "1.5", "description": "Siivous ja roskat"},
            {"day": "To", "hours": "", "area": ""},  # a blank row: left out
        ]}).json()


def test_table_cells_with_and_without_prices(client):
    h = _person(client, "rt1@example.com", role="light_entrepreneur")
    p = client.post("/api/projects", headers=h, json={"name": "Taulu", "hour_price": 25, "m2_price": 2}).json()
    vs5, _, hourly, pct = _ids(client.put(f"/api/projects/{p['id']}/price-items", headers=h,
                                          json=_items_payload()).json())
    code = client.post("/api/workcodes", headers=h, json={"code": 12, "description": "Siivous"}).json()["code"]
    rep = _mixed_report(client, h, p["id"], vs5, hourly, pct, code)

    # The API: every row has its €, and the report carries the project's prices
    amounts = [e["amount"] for e in rep["entries"]]
    assert amounts[:5] == [216.0, 106.0, 50.0, 27.0, 37.5]
    assert rep["hour_price"] == 25 and rep["m2_price"] == 2

    from app.models.project import Project
    from app.models.weekly_report import WeeklyReport
    from tests.conftest import TestingSessionLocal
    db = TestingSessionLocal()
    try:
        report = db.get(WeeklyReport, rep["id"])
        project = db.get(Project, p["id"])
        priced = report_table(report, project, {code: "Siivous"}, priced=True)
        plain = report_table(report, project, {code: "Siivous"}, priced=False)
    finally:
        db.close()

    ma, ti, ke, to = (d["rows"] for d in priced["days"][:4])
    assert ma[0] == {"hours": "8 t", "qty": "12 m²", "objects": "A-rappu", "phase": "VS5",
                     "unit_price": "18,00 €/m²", "amount": 216.0, "overtime": None}
    assert ma[1]["qty"] == "3 m²" and ma[1]["phase"] == "Siivous"  # the name only, no code number
    assert ma[1]["unit_price"] == "25,00 €/t · 2,00 €/m²" and ma[1]["amount"] == 106.0
    assert ti[0]["qty"] == "-" and ti[0]["unit_price"] == "25,00 €/t" and ti[0]["amount"] == 50.0
    assert ti[1]["phase"] == "Kipsilisä (15 %)" and ti[1]["unit_price"] == "15 %" and ti[1]["qty"] == "10 m²"
    assert ke[0]["hours"] == "1 t 30 min" and ke[0]["phase"] == "Siivous ja roskat" and ke[0]["amount"] == 37.5
    assert to == []  # the blank row is left out
    assert priced["hours"] == 16.5 and priced["amount"] == 436.5

    # Without prices: the same cells, no money
    assert plain["amount"] is None
    flat = [r for d in plain["days"] for r in d["rows"]]
    assert all(r["unit_price"] is None and r["amount"] is None for r in flat)
    assert [r["phase"] for r in flat] == [r["phase"] for d in priced["days"] for r in d["rows"]]

    # PDF: with prices by default, without on request
    with_p = _pdf_text(client.get(f"/api/reports/{rep['id']}/pdf", headers=h).content)
    assert "à-hinta" in with_p and "Summa" in with_p and "436,50 €" in with_p
    assert "Nimikkeet" not in with_p  # the separate items table is gone
    without = _pdf_text(client.get(f"/api/reports/{rep['id']}/pdf?prices=false", headers=h).content)
    assert "à-hinta" not in without and "€" not in without
    assert "Työvaihe / Nimike" in without and "12 m²" in without and "VS5" in without


def test_hidden_prices_cannot_be_asked_for(client):
    owner = _person(client, "rt2-owner@example.com", role="company")
    firm = _firm(client, owner, name="Taulu Oy", base=1870001)
    w = _person(client, "rt2-w@example.com")
    _join(client, owner, firm, w, "rt2-w@example.com")
    proj = client.post(f"/api/firms/{firm['id']}/projects", headers=owner,
                       json={"name": "Piilo", "hour_price": 40, "m2_price": 3}).json()
    client.put(f"/api/firms/{firm['id']}/projects/{proj['id']}/members", headers=owner,
               json={"user_ids": [_uid(client, w)]})
    saved = client.put(f"/api/projects/{proj['id']}/price-items", headers=owner, json=_items_payload()).json()
    vs5, *_ = _ids(saved)
    client.put(f"/api/projects/{proj['id']}/price-workers/{_uid(client, w)}", headers=owner,
               json={"price_list_id": saved["list"]["id"]})
    rep = client.post("/api/reports", headers=w, json={
        "week_number": 13, "year": 2026, "status": "saved", "project_id": proj["id"], "entries": [
            {"day": "Ma", "hours": "8", "price_item_id": vs5, "quantity": "10"},
            {"day": "Ti", "hours": "2", "area": "5", "description": "Paikkaus"}]}).json()

    # The worker sees no amounts and no project prices, and can't ask for them in the PDF
    assert [e["amount"] for e in rep["entries"]] == [None, None]
    assert rep["hour_price"] is None and rep["m2_price"] is None
    text = _pdf_text(client.get(f"/api/reports/{rep['id']}/pdf?prices=true", headers=w).content)
    assert "à-hinta" not in text and "€" not in text

    # The owner sees both rows' € and may print either version
    client.post(f"/api/reports/{rep['id']}/submit", headers=w)
    detail = client.get(f"/api/firms/{firm['id']}/reports/{rep['id']}", headers=owner).json()
    assert [e["amount"] for e in detail["entries"]] == [180.0, 95.0] and detail["amount"] == 275.0
    assert detail["hour_price"] == 40 and detail["m2_price"] == 3
    url = f"/api/firms/{firm['id']}/reports/{rep['id']}/pdf"
    assert "275,00 €" in _pdf_text(client.get(url, headers=owner).content)
    assert "€" not in _pdf_text(client.get(url + "?prices=false", headers=owner).content)


def test_quantity_column_only_when_used(client):
    """A week with hours only (work codes, hourly work) has no Määrä column."""
    h = _person(client, "rt3@example.com", role="light_entrepreneur")
    p = client.post("/api/projects", headers=h, json={"name": "Tunnit", "hour_price": 25}).json()
    rep = client.post("/api/reports", headers=h, json={
        "week_number": 14, "year": 2026, "status": "saved", "project_id": p["id"], "entries": [
            {"day": "Ti", "hours": "2", "objects": "7 kerros", "description": "Kertopuu siirto"}]}).json()
    url = f"/api/reports/{rep['id']}/pdf"
    for q in ("", "?prices=false"):
        text = _pdf_text(client.get(url + q, headers=h).content)
        assert "Määrä" not in text and "Työvaihe / Nimike" in text and "Kertopuu siirto" in text
    assert "50,00 €" in _pdf_text(client.get(url, headers=h).content)

    client.put(f"/api/reports/{rep['id']}", headers=h, json={"entries": [
        {"day": "Ti", "hours": "2", "area": "4", "description": "Kertopuu siirto"}]})
    assert "Määrä" in _pdf_text(client.get(url, headers=h).content)


def test_pdf_shows_work_code_names_without_numbers(client):
    h = _person(client, "rt4@example.com", role="light_entrepreneur")
    p = client.post("/api/projects", headers=h, json={"name": "Lisätyöt", "hour_price": 25}).json()
    client.post("/api/workcodes", headers=h, json={"code": 18, "description": "Kulmarauta siirto"})
    rep = client.post("/api/reports", headers=h, json={
        "week_number": 15, "year": 2026, "status": "saved", "project_id": p["id"], "entries": [
            {"day": "Ti", "hours": "1", "work_code": 18, "objects": "2 kerros"}]}).json()
    text = _pdf_text(client.get(f"/api/reports/{rep['id']}/pdf", headers=h).content)
    assert "Kulmarauta siirto" in text
    assert "18 - " not in text and "18 = " not in text and "Tyovaihe:" not in text
