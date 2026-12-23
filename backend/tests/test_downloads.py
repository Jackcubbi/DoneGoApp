"""Download tickets: a PDF link the browser can open straight from the user's click."""
from tests.test_firms import _person


def _report(client, h):
    p = client.post("/api/projects", headers=h, json={"name": "Lataus", "hour_price": 20}).json()
    return client.post("/api/reports", headers=h, json={
        "week_number": 16, "year": 2026, "status": "saved", "project_id": p["id"],
        "entries": [{"day": "Ma", "hours": "2", "description": "Testi"}]}).json()


def test_ticket_opens_only_its_own_pdf(client):
    h = _person(client, "dl1@example.com", role="light_entrepreneur")
    rep = _report(client, h)
    path = f"/api/reports/{rep['id']}/pdf"
    ticket = client.post("/api/downloads/ticket", headers=h, json={"path": path}).json()["ticket"]

    r = client.get(f"{path}?ticket={ticket}&prices=false")
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    assert "attachment" in r.headers["content-disposition"]

    # Not for another path, not as a login, not without one
    other = _report(client, h)
    assert client.get(f"/api/reports/{other['id']}/pdf?ticket={ticket}").status_code == 401
    assert client.get("/api/me", headers={"Authorization": f"Bearer {ticket}"}).status_code == 401
    assert client.get(path).status_code == 401
    assert client.get(f"{path}?ticket=garbage").status_code == 401

    # Only PDF paths get tickets; a ticket must be asked for while logged in
    assert client.post("/api/downloads/ticket", headers=h, json={"path": "/api/me"}).status_code == 400
    assert client.post("/api/downloads/ticket", json={"path": path}).status_code == 401


def test_ticket_does_not_bypass_report_access(client):
    owner = _person(client, "dl2-owner@example.com", role="light_entrepreneur")
    rep = _report(client, owner)
    other = _person(client, "dl2-other@example.com")
    path = f"/api/reports/{rep['id']}/pdf"
    ticket = client.post("/api/downloads/ticket", headers=other, json={"path": path}).json()["ticket"]
    assert client.get(f"{path}?ticket={ticket}").status_code == 404
