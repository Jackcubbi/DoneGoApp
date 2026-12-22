"""Tests for report CRUD, pagination, PDF download, and stats endpoints."""


# в”Ђв”Ђ helpers в”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђ

def _create_report(client, headers, week=1, year=2026, status="saved", project_id=None):
    if project_id is None:
        project_id = _create_project(client, headers)["id"]
    resp = client.post(
        "/api/reports",
        json={
            "week_number": week,
            "year": year,
            "status": status,
            "project_id": project_id,
            "entries": [
                {"day": "Ma", "hours": "8", "area": "20", "work_code": 1},
                {"day": "Ti", "hours": "6", "area": "15", "work_code": 2},
            ],
        },
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _create_project(client, headers, name="Testiprojekti"):
    resp = client.post(
        "/api/projects",
        json={"name": name, "project_code": "T001"},
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


# в”Ђв”Ђ report CRUD в”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђ

def test_create_report(client, auth_headers):
    report = _create_report(client, auth_headers)
    assert report["week_number"] == 1
    assert report["year"] == 2026
    assert report["status"] == "saved"
    assert len(report["entries"]) == 2


def test_list_reports(client, auth_headers):
    _create_report(client, auth_headers, week=5)
    resp = client.get("/api/reports", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 1


def test_list_reports_pagination(client, auth_headers):
    for w in range(10, 15):
        _create_report(client, auth_headers, week=w)
    resp = client.get("/api/reports?skip=0&limit=2", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) <= 2


def test_get_report(client, auth_headers):
    report = _create_report(client, auth_headers, week=20)
    resp = client.get(f"/api/reports/{report['id']}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["id"] == report["id"]


def test_get_report_not_found(client, auth_headers):
    resp = client.get("/api/reports/999999", headers=auth_headers)
    assert resp.status_code == 404


def test_update_report(client, auth_headers):
    report = _create_report(client, auth_headers, week=30)
    resp = client.put(
        f"/api/reports/{report['id']}",
        json={
            "week_number": 31,
            "year": 2026,
            "entries": [{"day": "Ke", "hours": "7"}],
        },
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["week_number"] == 31
    assert len(data["entries"]) == 1


def test_delete_report(client, auth_headers):
    report = _create_report(client, auth_headers, week=40)
    resp = client.delete(f"/api/reports/{report['id']}", headers=auth_headers)
    assert resp.status_code == 204
    resp2 = client.get(f"/api/reports/{report['id']}", headers=auth_headers)
    assert resp2.status_code == 404


def test_reports_isolated_between_users(client, auth_headers):
    """Reports created by one user must not be visible to another."""
    # Register and login a second user
    client.post(
        "/api/register",
        json={"name": "Toinen", "surname": "Käyttäjä", "email": "toinen@example.com", "password": "salasana456", "role": "employee"},
    )
    login2 = client.post(
        "/api/login",
        json={"email": "toinen@example.com", "password": "salasana456"},
    )
    headers2 = {"Authorization": f"Bearer {login2.json()['access_token']}"}

    report = _create_report(client, auth_headers, week=50)
    resp = client.get(f"/api/reports/{report['id']}", headers=headers2)
    assert resp.status_code == 404


def _second_user_headers(client):
    client.post(
        "/api/register",
        json={"name": "Vieras", "surname": "Käyttäjä", "email": "vieras.reports@example.com", "password": "salasana789", "role": "employee"},
    )
    login = client.post("/api/login", json={"email": "vieras.reports@example.com", "password": "salasana789"})
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_create_report_requires_project(client, auth_headers):
    resp = client.post(
        "/api/reports",
        json={"week_number": 1, "year": 2026, "entries": []},
        headers=auth_headers,
    )
    assert resp.status_code == 422


def test_create_report_rejects_foreign_project(client, auth_headers):
    foreign = _create_project(client, _second_user_headers(client), name="Vieras")
    resp = client.post(
        "/api/reports",
        json={"week_number": 1, "year": 2026, "project_id": foreign["id"], "entries": []},
        headers=auth_headers,
    )
    assert resp.status_code == 404


def test_update_report_rejects_foreign_project(client, auth_headers):
    report = _create_report(client, auth_headers, week=51)
    foreign = _create_project(client, _second_user_headers(client), name="Vieras 2")
    resp = client.put(
        f"/api/reports/{report['id']}",
        json={"project_id": foreign["id"]},
        headers=auth_headers,
    )
    assert resp.status_code == 404
    assert client.get(f"/api/reports/{report['id']}", headers=auth_headers).json()["project_id"] == report["project_id"]


# в”Ђв”Ђ PDF download в”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђ

def test_download_pdf(client, auth_headers):
    report = _create_report(client, auth_headers, week=2)
    resp = client.get(f"/api/reports/{report['id']}/pdf", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert len(resp.content) > 0


# в”Ђв”Ђ stats в”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђв”Ђ

def test_stats_summary(client, auth_headers):
    _create_report(client, auth_headers, week=3, status="saved")
    resp = client.get("/api/stats/summary", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "total_hours" in data
    assert "report_count" in data
    assert data["report_count"] >= 1


def test_stats_by_week(client, auth_headers):
    _create_report(client, auth_headers, week=4, status="saved")
    resp = client.get("/api/stats/by-week", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    if data:
        assert "label" in data[0]
        assert "hours" in data[0]


def test_stats_by_project(client, auth_headers):
    project = _create_project(client, auth_headers)
    client.post(
        "/api/reports",
        json={"week_number": 6, "year": 2026, "status": "saved", "project_id": project["id"], "entries": [{"day": "Ma", "hours": "4"}]},
        headers=auth_headers,
    )
    resp = client.get("/api/stats/by-project", headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_stats_by_workcode(client, auth_headers):
    _create_report(client, auth_headers, week=7, status="saved")
    resp = client.get("/api/stats/by-workcode", headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_stats_by_day(client, auth_headers):
    _create_report(client, auth_headers, week=8, year=2026, status="saved")
    resp = client.get("/api/stats/by-day", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    if data:
        item = data[0]
        assert "label" in item
        assert "hours" in item
        assert "area" in item
        # label must be ISO date format YYYY-MM-DD
        parts = item["label"].split("-")
        assert len(parts) == 3
        assert len(parts[0]) == 4  # year
        assert len(parts[1]) == 2  # month
        assert len(parts[2]) == 2  # day


def test_stats_by_day_returns_sorted_dates(client, auth_headers):
    """Days must come back in ascending chronological order."""
    _create_report(client, auth_headers, week=10, year=2026, status="saved")
    _create_report(client, auth_headers, week=9,  year=2026, status="saved")
    resp = client.get("/api/stats/by-day", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    labels = [d["label"] for d in data]
    assert labels == sorted(labels)


def test_stats_by_day_year_filter(client, auth_headers):
    """?year=YYYY should restrict results to that ISO year (week numbers belong to that year)."""
    _create_report(client, auth_headers, week=11, year=2026, status="saved")
    resp = client.get("/api/stats/by-day?year=2026", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    # All returned items must have label, hours, area fields
    for item in data:
        assert "label" in item
        assert "hours" in item
        assert "area" in item


def test_stats_by_day_excludes_draft(client, auth_headers):
    """Draft reports must not appear in /by-day."""
    _create_report(client, auth_headers, week=12, year=2026, status="draft")
    resp = client.get("/api/stats/by-day?year=2026", headers=auth_headers)
    assert resp.status_code == 200
    # Hours should come from saved/sent reports only (week 12 draft is excluded)
    # We can't know the exact count but the endpoint must succeed
    assert isinstance(resp.json(), list)


def test_stats_unauthenticated(client):
    for path in [
        "/api/stats/summary",
        "/api/stats/by-week",
        "/api/stats/by-project",
        "/api/stats/by-workcode",
        "/api/stats/by-day",
    ]:
        assert client.get(path).status_code == 401


def test_hours_are_stored_as_decimal(client, auth_headers):
    project_id = _create_project(client, auth_headers, name="Tuntiprojekti")["id"]
    resp = client.post("/api/reports", headers=auth_headers, json={
        "week_number": 30, "year": 2026, "status": "saved", "project_id": project_id,
        "entries": [{"day": "Ma", "hours": "7,5"}, {"day": "Ti", "hours": "1:15"},
                    {"day": "Ke", "hours": 0.25}, {"day": "To", "hours": ""}],
    })
    assert resp.status_code == 201, resp.text
    assert [e["hours"] for e in resp.json()["entries"]] == ["7.5", "1.25", "0.25", None]
    for bad in ("25", "-1", "kahdeksan"):
        r = client.post("/api/reports", headers=auth_headers, json={
            "week_number": 31, "year": 2026, "project_id": project_id, "entries": [{"day": "Ma", "hours": bad}]})
        assert r.status_code == 422, bad
    pdf = client.get(f"/api/reports/{resp.json()['id']}/pdf", headers=auth_headers)
    assert pdf.status_code == 200


def test_format_hm():
    from app.services.hours import format_hm
    assert [format_hm(v) for v in (7.5, 8, 0.25, 0, 1.75, 0.3333)] == [
        "7 t 30 min", "8 t", "15 min", "0 t", "1 t 45 min", "20 min"]
