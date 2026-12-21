"""Tests for the platform admin: access, overview, users, settings, audit, security."""
from datetime import timedelta

import pytest

from app.config import settings
from app.models.admin import AuditLog, PasswordReset
from app.models.user import User
from app.services.accounts import utcnow
from tests.conftest import TestingSessionLocal
from tests.test_account import _login, _user
from tests.test_reports import _create_report


def _make_admin(email):
    with TestingSessionLocal() as db:
        user = db.query(User).filter(User.email == email).one()
        user.admin_flag = True
        db.commit()
        return user.id


def _uid(email):
    with TestingSessionLocal() as db:
        return db.query(User).filter(User.email == email).one().id


@pytest.fixture(scope="module")
def admin_h(client):
    h = _user(client, "boss@example.com")
    _make_admin("boss@example.com")
    return h


def test_non_admin_gets_403(client, auth_headers):
    for method, path in [
        ("get", "/api/admin/overview"), ("get", "/api/admin/users"), ("get", "/api/admin/users/1"),
        ("post", "/api/admin/users/1/block"), ("delete", "/api/admin/users/1"),
        ("get", "/api/admin/settings"), ("put", "/api/admin/settings"), ("get", "/api/admin/audit"),
    ]:
        resp = getattr(client, method)(path, headers=auth_headers, **({"json": {}} if method == "put" else {}))
        assert resp.status_code == 403, (method, path, resp.status_code)


def test_me_shows_admin_flag(client, admin_h, auth_headers):
    assert client.get("/api/me", headers=admin_h).json()["is_admin"] is True
    assert client.get("/api/me", headers=auth_headers).json()["is_admin"] is False


def test_overview(client, admin_h):
    data = client.get("/api/admin/overview", headers=admin_h).json()
    assert data["users_total"] >= 2
    assert data["admins"] >= 1
    assert len(data["signups_by_week"]) == 12
    assert sum(w["count"] for w in data["signups_by_week"]) >= 1
    assert sum(data["roles"].values()) == data["users_total"]


def test_user_list_and_detail_without_report_contents(client, admin_h):
    h = _user(client, "listattava@example.com")
    _create_report(client, h)
    resp = client.get("/api/admin/users", params={"q": "listattava"}, headers=admin_h).json()
    assert resp["total"] == 1
    row = resp["items"][0]
    assert row["report_count"] == 1 and row["project_count"] == 1
    assert row["role"] == "self_employed"

    detail = client.get(f"/api/admin/users/{row['id']}", headers=admin_h).json()
    assert detail["email"] == "listattava@example.com"
    text = str(detail)
    for private in ("entries", "objects", "hours", "password_hash"):
        assert private not in text

    filtered = client.get("/api/admin/users", params={"role": "company"}, headers=admin_h).json()
    assert all(u["role"] == "company" for u in filtered["items"])


def test_block_stops_existing_session(client, admin_h):
    h = _user(client, "estetty@example.com")
    uid = _uid("estetty@example.com")
    assert client.post(f"/api/admin/users/{uid}/block", headers=admin_h).status_code == 200
    assert client.get("/api/me", headers=h).status_code == 403
    login = client.post("/api/login", json={"email": "estetty@example.com", "password": "salasana321"})
    assert login.status_code == 403 and login.json()["detail"] == "Account blocked"

    blocked = client.get("/api/admin/users", params={"status": "blocked"}, headers=admin_h).json()
    assert uid in [u["id"] for u in blocked["items"]]

    assert client.post(f"/api/admin/users/{uid}/unblock", headers=admin_h).status_code == 200
    assert client.get("/api/me", headers=h).status_code == 200


def test_cannot_act_on_self_or_protected_admin(client, admin_h, monkeypatch):
    me = _uid("boss@example.com")
    assert client.post(f"/api/admin/users/{me}/block", headers=admin_h).status_code == 400
    assert client.post(f"/api/admin/users/{me}/admin", json={"is_admin": False}, headers=admin_h).status_code == 400
    assert client.delete(f"/api/admin/users/{me}", headers=admin_h).status_code == 400

    _user(client, "omistaja@example.com")
    owner = _uid("omistaja@example.com")
    monkeypatch.setattr(settings, "ADMIN_EMAILS", "Omistaja@Example.com")
    assert client.post(f"/api/admin/users/{owner}/block", headers=admin_h).status_code == 400
    assert client.delete(f"/api/admin/users/{owner}", headers=admin_h).status_code == 400
    detail = client.get(f"/api/admin/users/{owner}", headers=admin_h).json()
    assert detail["is_admin"] and detail["is_protected_admin"]


def test_grant_and_revoke_admin(client, admin_h):
    h = _user(client, "apulainen@example.com")
    uid = _uid("apulainen@example.com")
    client.post(f"/api/admin/users/{uid}/admin", json={"is_admin": True}, headers=admin_h)
    assert client.get("/api/admin/overview", headers=h).status_code == 200
    client.post(f"/api/admin/users/{uid}/admin", json={"is_admin": False}, headers=admin_h)
    assert client.get("/api/admin/overview", headers=h).status_code == 403


def test_delete_user(client, admin_h):
    h = _user(client, "poistettava@example.com")
    _create_report(client, h)
    uid = _uid("poistettava@example.com")
    assert client.delete(f"/api/admin/users/{uid}", headers=admin_h).status_code == 200
    assert client.get(f"/api/admin/users/{uid}", headers=admin_h).status_code == 404
    assert _login(client, "poistettava@example.com", "salasana321") is None
    log = client.get("/api/admin/audit", params={"action": "user_deleted"}, headers=admin_h).json()
    assert log["items"][0]["details"]["email"] == "poistettava@example.com"


def test_export_user(client, admin_h):
    _user(client, "vietava@example.com")
    uid = _uid("vietava@example.com")
    resp = client.get(f"/api/admin/users/{uid}/export", headers=admin_h)
    assert resp.status_code == 200
    assert resp.json()["user"]["email"] == "vietava@example.com"


def test_reset_link_single_use_and_expiry(client, admin_h):
    _user(client, "unohti@example.com")
    uid = _uid("unohti@example.com")
    path = client.post(f"/api/admin/users/{uid}/reset-link", headers=admin_h).json()["path"]
    token = path.split("token=")[1]

    assert client.post("/api/password-reset", json={"token": token, "new_password": "123"}).status_code == 422
    ok = client.post("/api/password-reset", json={"token": token, "new_password": "uusiSalasana1"})
    assert ok.status_code == 204
    assert _login(client, "unohti@example.com", "uusiSalasana1") is not None
    again = client.post("/api/password-reset", json={"token": token, "new_password": "kolmasSalasana"})
    assert again.status_code == 400

    # An expired link fails
    path2 = client.post(f"/api/admin/users/{uid}/reset-link", headers=admin_h).json()["path"]
    with TestingSessionLocal() as db:
        for r in db.query(PasswordReset).filter_by(user_id=uid, used_at=None):
            r.expires_at = utcnow() - timedelta(minutes=1)
        db.commit()
    expired = client.post("/api/password-reset", json={"token": path2.split("token=")[1], "new_password": "x" * 8})
    assert expired.status_code == 400
    assert client.post("/api/password-reset", json={"token": "nonsense", "new_password": "x" * 8}).status_code == 400


def test_login_throttling(client):
    _user(client, "arvaaja@example.com")
    for _ in range(5):
        r = client.post("/api/login", json={"email": "arvaaja@example.com", "password": "väärin"})
        assert r.status_code == 401
    # 6th try is refused even with the right password
    r = client.post("/api/login", json={"email": "arvaaja@example.com", "password": "salasana321"})
    assert r.status_code == 429
    with TestingSessionLocal() as db:
        assert db.query(AuditLog).filter_by(action="login_failed", email="arvaaja@example.com").count() == 5
        # After the window passes, sign-in works again
        for row in db.query(AuditLog).filter_by(email="arvaaja@example.com"):
            row.at = utcnow() - timedelta(minutes=16)
        db.commit()
    assert _login(client, "arvaaja@example.com", "salasana321") is not None


def test_settings_registration_and_announcement(client, admin_h):
    cfg = client.get("/api/app-config").json()
    assert cfg["registration_open"] is True

    resp = client.put("/api/admin/settings", headers=admin_h, json={
        "registration_open": False,
        "announcement": {"text": "Huoltokatko klo 22", "level": "warning", "active": True},
    })
    assert resp.status_code == 200
    cfg = client.get("/api/app-config").json()
    assert cfg["registration_open"] is False
    assert cfg["announcement"]["text"] == "Huoltokatko klo 22"
    closed = client.post("/api/register", json={
        "name": "Ei", "surname": "Pääse", "email": "suljettu@example.com",
        "password": "salasana1", "role": "employee",
    })
    assert closed.status_code == 403

    log = client.get("/api/admin/audit", params={"action": "settings_changed"}, headers=admin_h).json()
    assert log["items"][0]["details"]["registration_open"] == [True, False]

    client.put("/api/admin/settings", headers=admin_h, json={
        "registration_open": True, "announcement": {"text": "", "active": False},
    })
    assert client.get("/api/app-config").json()["registration_open"] is True


def test_audit_log_records_admin_actions(client, admin_h):
    _user(client, "lokitettu@example.com")
    uid = _uid("lokitettu@example.com")
    client.post(f"/api/admin/users/{uid}/block", headers=admin_h)
    client.post(f"/api/admin/users/{uid}/unblock", headers=admin_h)
    log = client.get("/api/admin/audit", params={"user_id": uid}, headers=admin_h).json()
    actions = [r["action"] for r in log["items"]]
    assert actions[:2] == ["user_unblocked", "user_blocked"]
    assert log["items"][0]["actor"] == "Asetus Testi"
