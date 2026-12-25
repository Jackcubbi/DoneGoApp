"""Overtime: a row's hours can carry a premium (+50, +100 or +200 %) on the hour price."""
from tests.test_price_lists import _ids, _items_payload
from tests.test_report_table import _pdf_text
from tests.test_firms import _person


def test_overtime_premium_on_priced_hours(client):
    h = _person(client, "ot1@example.com", role="light_entrepreneur")
    p = client.post("/api/projects", headers=h, json={"name": "Ylityö", "hour_price": 30, "m2_price": 2}).json()
    vs5, _, hourly, _ = _ids(client.put(f"/api/projects/{p['id']}/price-items", headers=h,
                                        json=_items_payload()).json())
    rep = client.post("/api/reports", headers=h, json={
        "week_number": 20, "year": 2026, "status": "saved", "project_id": p["id"], "entries": [
            # one day split by rate: 4 h normal, 2 h +50 %, 2 h +100 %
            {"day": "La", "hours": "4", "description": "Purku"},
            {"day": "La", "hours": "2", "description": "Purku", "overtime": 50},
            {"day": "La", "hours": "2", "description": "Purku", "overtime": "100"},
            {"day": "Su", "hours": "2", "price_item_id": hourly, "overtime": 200},  # hourly item: project 30 €/h
            {"day": "Su", "hours": "1", "area": "5", "description": "Paikkaus", "overtime": 100},
            {"day": "Ma", "hours": "3", "price_item_id": vs5, "quantity": "10", "overtime": 50},  # € by m²
            {"day": "Ti", "overtime": 50, "description": "Ei tunteja"},  # no hours: no premium kept
        ]}).json()
    e = rep["entries"]
    assert [x["overtime"] for x in e] == [None, 50, 100, 200, 100, 50, None]
    assert [x["amount"] for x in e] == [120.0, 90.0, 120.0, 180.0, 70.0, 180.0, None]

    # The PDF names the premium on the row and lists overtime hours per rate
    text = _pdf_text(client.get(f"/api/reports/{rep['id']}/pdf", headers=h).content)
    assert "ylityö +50 %" in text and "Ylityö +200 %" not in text  # the hourly item row has a name
    assert "+50 %: 5 t" in text and "+100 %: 3 t" in text and "+200 %: 2 t" in text

    # A saved week keeps the premium: re-saving with an unchanged row gives the same €
    upd = client.put(f"/api/reports/{rep['id']}", headers=h, json={"entries": [
        {"day": "Su", "hours": "2", "price_item_id": hourly, "overtime": 200}]}).json()
    assert upd["entries"][0]["amount"] == 180.0


def test_overtime_only_known_rates(client):
    h = _person(client, "ot2@example.com", role="light_entrepreneur")
    p = client.post("/api/projects", headers=h, json={"name": "Ylityö 2", "hour_price": 30}).json()
    bad = client.post("/api/reports", headers=h, json={
        "week_number": 21, "year": 2026, "status": "saved", "project_id": p["id"],
        "entries": [{"day": "Ma", "hours": "2", "overtime": 75}]})
    assert bad.status_code == 422
    ok = client.post("/api/reports", headers=h, json={
        "week_number": 21, "year": 2026, "status": "saved", "project_id": p["id"],
        "entries": [{"day": "Ma", "hours": "2", "overtime": 0}]}).json()
    assert ok["entries"][0]["overtime"] is None and ok["entries"][0]["amount"] == 60.0


def test_firm_worker_sees_hour_price_when_shown(client):
    from tests.test_firms import _firm, _join, _uid
    owner = _person(client, "ot-owner@example.com", role="company")
    firm = _firm(client, owner, name="Tunti Oy", base=1990002)
    w = _person(client, "ot-w@example.com")
    _join(client, owner, firm, w, "ot-w@example.com")
    proj = client.post(f"/api/firms/{firm['id']}/projects", headers=owner,
                       json={"name": "Tuntihinta", "hour_price": 35}).json()
    client.put(f"/api/firms/{firm['id']}/projects/{proj['id']}/members", headers=owner,
               json={"user_ids": [_uid(client, w)]})
    url = f"/api/projects/{proj['id']}"
    mine = lambda: next(p for p in client.get("/api/projects", headers=w).json() if p["id"] == proj["id"])

    # Prices hidden (the default): the worker gets no hour price anywhere
    assert mine()["hour_price"] is None and client.get(f"{url}/price-items", headers=w).json()["hour_price"] is None

    # Shown: the same 35 €/h for every worker, also in the report form's price data
    client.put(f"{url}/price-items", headers=owner, json={"items": [], "show_prices": True})
    assert mine()["hour_price"] == 35
    seen = client.get(f"{url}/price-items", headers=w).json()
    assert seen["hour_price"] == 35 and "m2_price" in seen
    rep = client.post("/api/reports", headers=w, json={
        "week_number": 52, "year": 2026, "status": "saved", "project_id": proj["id"], "entries": [
            {"day": "Ma", "hours": "3", "description": "Kulmarauta siirto", "overtime": 50}]}).json()
    assert rep["entries"][0]["amount"] == 157.5
