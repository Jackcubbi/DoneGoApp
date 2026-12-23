"""Tests for the account settings endpoints: profile, password, email, export, delete."""
from app.models.project import Project
from app.models.weekly_report import WeeklyReport
from app.models.work_code import WorkCode
from app.models.work_entry import WorkEntry
from tests.conftest import TestingSessionLocal
from tests.test_reports import _create_report


def _user(client, email, password="salasana321"):
    resp = client.post(
        "/api/register",
        json={"name": "Asetus", "surname": "Testi", "email": email,
              "password": password, "role": "self_employed"},
    )
    assert resp.status_code == 201, resp.text
    return _login(client, email, password)


def _login(client, email, password):
    resp = client.post("/api/login", json={"email": email, "password": password})
    if resp.status_code != 200:
        return None
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_update_profile_and_business_details(client):
    h = _user(client, "profiili@example.com")
    resp = client.patch("/api/me", headers=h, json={
        "name": "Uusi", "phone": "+358 40 111 2222", "company_name": "AR One",
        "business_id": "3649676-5", "iban": "fi21 1234 5600 0007 85", "address": "  ",
    })
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["name"] == "Uusi"
    assert data["surname"] == "Testi"  # untouched
    assert data["business_id"] == "3649676-5"
    assert data["iban"] == "FI2112345600000785"
    assert data["address"] is None


def test_update_rejects_bad_values(client):
    h = _user(client, "huonot@example.com")
    assert client.patch("/api/me", headers=h, json={"name": " "}).status_code == 422
    assert client.patch("/api/me", headers=h, json={"business_id": "3649676-4"}).status_code == 422
    assert client.patch("/api/me", headers=h, json={"business_id": "123"}).status_code == 422
    assert client.patch("/api/me", headers=h, json={"iban": "FI2112345600000786"}).status_code == 422


def test_change_password(client):
    h = _user(client, "salasana@example.com")
    bad = client.post("/api/me/password", headers=h,
                      json={"current_password": "väärä", "new_password": "uusisalasana"})
    assert bad.status_code == 400
    short = client.post("/api/me/password", headers=h,
                        json={"current_password": "salasana321", "new_password": "123"})
    assert short.status_code == 422
    ok = client.post("/api/me/password", headers=h,
                     json={"current_password": "salasana321", "new_password": "uusisalasana"})
    assert ok.status_code == 204
    assert _login(client, "salasana@example.com", "salasana321") is None
    assert _login(client, "salasana@example.com", "uusisalasana") is not None


def test_change_email(client, registered_user):
    h = _user(client, "vanha@example.com")
    assert client.post("/api/me/email", headers=h,
                       json={"password": "väärä", "new_email": "uusi@example.com"}).status_code == 400
    taken = client.post("/api/me/email", headers=h,
                        json={"password": "salasana321", "new_email": registered_user["email"]})
    assert taken.status_code == 400
    ok = client.post("/api/me/email", headers=h,
                     json={"password": "salasana321", "new_email": "uusi@example.com"})
    assert ok.status_code == 200
    assert ok.json()["email"] == "uusi@example.com"
    assert client.get("/api/me", headers=h).status_code == 200  # token still valid
    assert _login(client, "uusi@example.com", "salasana321") is not None
    assert _login(client, "vanha@example.com", "salasana321") is None


def test_export(client):
    h = _user(client, "vienti@example.com")
    report = _create_report(client, h)
    client.post("/api/workcodes", headers=h, json={"code": 1, "description": "Kulmaraudan siirto"})
    resp = client.get("/api/me/export", headers=h)
    assert resp.status_code == 200
    assert "attachment" in resp.headers["content-disposition"]
    data = resp.json()
    assert data["user"]["email"] == "vienti@example.com"
    assert "password_hash" not in data["user"]
    assert [r["id"] for r in data["reports"]] == [report["id"]]
    assert len(data["reports"][0]["entries"]) == 2
    assert len(data["projects"]) == 1
    assert [w["description"] for w in data["work_codes"]] == ["Kulmaraudan siirto"]


def test_delete_account(client, auth_headers):
    h = _user(client, "poisto@example.com")
    report = _create_report(client, h)
    uid = client.get("/api/me", headers=h).json()["id"]
    assert client.post("/api/me/delete", headers=h, json={"password": "väärä"}).status_code == 400
    assert client.post("/api/me/delete", headers=h, json={"password": "salasana321"}).status_code == 204
    assert client.get("/api/me", headers=h).status_code == 401
    assert _login(client, "poisto@example.com", "salasana321") is None
    with TestingSessionLocal() as db:
        assert db.query(WeeklyReport).filter_by(user_id=uid).count() == 0
        assert db.query(WorkEntry).filter_by(report_id=report["id"]).count() == 0
        assert db.query(Project).filter_by(user_id=uid).count() == 0
        assert db.query(WorkCode).filter_by(user_id=uid).count() == 0
    # Other users are unaffected and cannot see the deleted report
    assert client.get(f"/api/reports/{report['id']}", headers=auth_headers).status_code == 404
    # The address can be registered again
    assert _user(client, "poisto@example.com") is not None
