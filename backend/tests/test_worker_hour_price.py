"""A worker's own hour price on a firm project (Hinnasto → Tekijät): it replaces the
project's hour price for that worker's priced hours; overtime goes on top."""
from tests.test_firms import _firm, _join, _person, _uid
from tests.test_report_table import _pdf_text


def _setup(client, tag, base):
    owner = _person(client, f"{tag}-owner@example.com", role="company")
    firm = _firm(client, owner, name=f"Palkka {tag} Oy", base=base)
    a = _person(client, f"{tag}-a@example.com")
    b = _person(client, f"{tag}-b@example.com")
    _join(client, owner, firm, a, f"{tag}-a@example.com")
    _join(client, owner, firm, b, f"{tag}-b@example.com")
    proj = client.post(f"/api/firms/{firm['id']}/projects", headers=owner,
                       json={"name": "Tuntipalkka", "hour_price": 35}).json()
    client.put(f"/api/firms/{firm['id']}/projects/{proj['id']}/members", headers=owner,
               json={"user_ids": [_uid(client, a), _uid(client, b)]})
    url = f"/api/projects/{proj['id']}"
    saved = client.put(f"{url}/price-items", headers=owner, json={"items": [
        {"name": "Tuntityö", "kind": "hourly", "unit": "h", "price": None, "children": []}], "show_prices": True}).json()
    for w in (a, b):
        client.put(f"{url}/price-workers/{_uid(client, w)}", headers=owner, json={"price_list_id": saved["list"]["id"]})
    return owner, firm, a, b, proj, url, saved["items"][0]["id"]


def _week(client, h, project_id, hourly):
    return client.post("/api/reports", headers=h, json={
        "week_number": 30, "year": 2026, "status": "saved", "project_id": project_id, "entries": [
            {"day": "Ma", "hours": "2", "description": "Purku"},
            {"day": "Ti", "hours": "2", "description": "Purku", "overtime": 50},
            {"day": "Ke", "hours": "1", "price_item_id": hourly},
        ]}).json()


def test_worker_own_hour_price(client):
    owner, firm, a, b, proj, url, hourly = _setup(client, "whp1", 1990003)
    a_id = _uid(client, a)
    r = client.put(f"{url}/price-workers/{a_id}/hour-price", headers=owner, json={"hour_price": 40})
    assert r.status_code == 200 and r.json()["hour_price"] == 40 and r.json()["project_hour_price"] == 35
    workers = {w["user_id"]: w for w in client.get(f"{url}/price-workers", headers=owner).json()}
    assert workers[a_id]["hour_price"] == 40 and workers[_uid(client, b)]["hour_price"] is None

    # Each worker's report form gets their own hour price
    assert client.get(f"{url}/price-items", headers=a).json()["hour_price"] == 40
    assert client.get(f"{url}/price-items", headers=b).json()["hour_price"] == 35

    rep_a = _week(client, a, proj["id"], hourly)
    rep_b = _week(client, b, proj["id"], hourly)
    assert [e["amount"] for e in rep_a["entries"]] == [80.0, 120.0, 40.0]
    assert [e["amount"] for e in rep_b["entries"]] == [70.0, 105.0, 35.0]
    assert rep_a["hour_price"] == 40

    # The PDF, the firm's view and the worker's statistics use the same rate
    assert "40,00 €/t" in _pdf_text(client.get(f"/api/reports/{rep_a['id']}/pdf", headers=a).content)
    client.post(f"/api/reports/{rep_a['id']}/submit", headers=a)
    detail = client.get(f"/api/firms/{firm['id']}/reports/{rep_a['id']}", headers=owner).json()
    assert detail["amount"] == 240.0
    assert "40,00 €/t" in _pdf_text(client.get(f"/api/firms/{firm['id']}/reports/{rep_a['id']}/pdf", headers=owner).content)
    assert client.get("/api/stats/summary", headers=a).json()["total_earnings"] == 240.0

    # Cleared: back to the project's hour price (plain rows are priced live)
    client.put(f"{url}/price-workers/{a_id}/hour-price", headers=owner, json={"hour_price": None})
    assert client.get(f"{url}/price-items", headers=a).json()["hour_price"] == 35
    again = client.get(f"/api/reports/{rep_a['id']}", headers=a).json()
    assert [e["amount"] for e in again["entries"]][:2] == [70.0, 105.0]


def test_only_managers_set_hour_prices(client):
    owner, firm, a, b, proj, url, _ = _setup(client, "whp2", 1990004)
    a_id = _uid(client, a)
    assert client.put(f"{url}/price-workers/{a_id}/hour-price", headers=a, json={"hour_price": 99}).status_code == 404
    assert client.put(f"{url}/price-workers/{a_id}/hour-price", headers=owner, json={"hour_price": -1}).status_code == 422
    assert client.put(f"{url}/price-workers/99999/hour-price", headers=owner, json={"hour_price": 10}).status_code == 404
