"""Column switches: a report uses hours, overtime and/or item; what is off is not kept."""
from tests.test_price_lists import _ids, _items_payload
from tests.test_report_table import _pdf_text
from tests.test_firms import _person


def _project(client, h, name):
    p = client.post("/api/projects", headers=h, json={"name": name, "hour_price": 30, "m2_price": 2}).json()
    vs5, _, hourly, _ = _ids(client.put(f"/api/projects/{p['id']}/price-items", headers=h,
                                        json=_items_payload()).json())
    return p, vs5, hourly


def _report(client, h, pid, week, entries, columns=None):
    body = {"week_number": week, "year": 2026, "status": "saved", "project_id": pid, "entries": entries}
    if columns is not None:
        body["columns"] = columns
    return client.post("/api/reports", headers=h, json=body)


def test_columns_default_round_trip_and_last(client):
    h = _person(client, "cols1-e2e-t@example.com", role="light_entrepreneur")
    p, vs5, _ = _project(client, h, "Sarakkeet")
    url = f"/api/projects/{p['id']}/price-items"
    assert client.get(url, headers=h).json()["last_columns"] is None

    # No switches sent (an older client): hours and item, plus overtime when a row has it
    plain = _report(client, h, p["id"], 10, [{"day": "Ma", "hours": "2", "description": "Työ"}]).json()
    assert plain["columns"] == ["hours", "item"]
    ot = _report(client, h, p["id"], 11, [{"day": "Ma", "hours": "2", "overtime": 50}]).json()
    assert ot["columns"] == ["hours", "overtime", "item"] and ot["entries"][0]["overtime"] == 50

    # Saved in a fixed order; a new report starts from the latest one
    rep = _report(client, h, p["id"], 12, [{"day": "Ma", "hours": "2"}], ["item", "overtime", "hours"]).json()
    assert rep["columns"] == ["hours", "overtime", "item"]
    upd = client.put(f"/api/reports/{rep['id']}", headers=h, json={
        "columns": ["hours"], "entries": [{"day": "Ma", "hours": "2"}]}).json()
    assert upd["columns"] == ["hours"]
    assert client.get(url, headers=h).json()["last_columns"] == ["hours"]
    assert client.get(f"/api/reports/{rep['id']}", headers=h).json()["columns"] == ["hours"]

    # Unknown names and neither hours nor item are refused; overtime without hours is dropped
    assert _report(client, h, p["id"], 13, [], ["hours", "km"]).status_code == 422
    assert _report(client, h, p["id"], 13, [], ["overtime"]).status_code == 422
    assert _report(client, h, p["id"], 13, [], ["overtime", "item"]).json()["columns"] == ["item"]


def test_switched_off_columns_are_cleared(client):
    h = _person(client, "cols2-e2e-t@example.com", role="light_entrepreneur")
    p, vs5, hourly = _project(client, h, "Sarakkeet 2")

    # Overtime off: the premium goes, the hours stay
    rep = _report(client, h, p["id"], 20, [{"day": "Ma", "hours": "2", "description": "Työ", "overtime": 100}],
                  ["hours", "item"]).json()
    assert rep["entries"][0]["overtime"] is None and rep["entries"][0]["amount"] == 60.0

    # Item off: the item, code and own description go; m² and the work area stay and are paid
    rep = _report(client, h, p["id"], 21, [
        {"day": "Ma", "hours": "2", "area": "5", "objects": "A-talo", "description": "Oma", "overtime": 50},
        {"day": "Ti", "hours": "1", "price_item_id": vs5, "quantity": "10"},
    ], ["hours", "overtime"]).json()
    ma, ti = rep["entries"]
    assert ma["description"] is None and ma["objects"] == "A-talo" and ma["overtime"] == 50
    assert ma["amount"] == 2 * 30 * 1.5 + 5 * 2
    assert ti["price_item_id"] is None and ti["quantity"] is None and ti["amount"] == 30.0

    # Hours off: no hours, no premium; items by quantity still priced
    rep = _report(client, h, p["id"], 22, [
        {"day": "Ma", "hours": "8", "overtime": 50, "price_item_id": vs5, "quantity": "10"}], ["item"]).json()
    e = rep["entries"][0]
    assert e["hours"] is None and e["overtime"] is None and e["price_item_id"] == vs5 and e["amount"]
    # ... but an hourly item can't be counted without hours
    assert _report(client, h, p["id"], 23, [{"day": "Ma", "price_item_id": hourly}], ["item"]).status_code == 422

    # The PDF leaves out what the report doesn't use
    text = _pdf_text(client.get(f"/api/reports/{rep['id']}/pdf", headers=h).content)
    assert "Tunnit" not in text and "Työvaihe / Nimike" in text
    hours_only = _report(client, h, p["id"], 24, [{"day": "Ma", "hours": "3", "overtime": 50}],
                         ["hours", "overtime"]).json()
    text = _pdf_text(client.get(f"/api/reports/{hours_only['id']}/pdf", headers=h).content)
    assert "Tunnit" in text and "Työvaihe / Nimike" not in text and "+50 %" in text
