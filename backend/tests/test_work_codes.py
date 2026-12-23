"""Tests for work code CRUD endpoints."""


# ── helpers ───────────────────────────────────────────────────────────────────

def _create_workcode(client, headers, code=100, description="Testikoodi"):
    resp = client.post(
        "/api/workcodes",
        json={"code": code, "description": description},
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


# ── CRUD ──────────────────────────────────────────────────────────────────────

def test_create_workcode(client, auth_headers):
    wc = _create_workcode(client, auth_headers, code=1001, description="Pohjatyöt")
    assert wc["code"] == 1001
    assert wc["description"] == "Pohjatyöt"
    assert "id" in wc


def test_list_workcodes(client, auth_headers):
    _create_workcode(client, auth_headers, code=1002, description="Betonointi")
    resp = client.get("/api/workcodes", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    codes = [w["code"] for w in data]
    assert 1002 in codes


def test_new_user_starts_without_codes(client):
    """No starter codes: the user creates their own, and they are editable."""
    from tests.test_firms import _person

    h = _person(client, "wc-default@example.com")
    assert client.get("/api/workcodes", headers=h).json() == []
    created = client.post("/api/workcodes", headers=h, json={"code": 1, "description": "Kulmaraudan siirto"})
    assert created.status_code == 201 and created.json()["user_id"] is not None
    data = [created.json()]

    resp = client.put(
        f"/api/workcodes/{data[0]['id']}",
        json={"description": "Oma kuvaus"},
        headers=h,
    )
    assert resp.status_code == 200
    assert resp.json()["description"] == "Oma kuvaus"


def test_move_system_codes_to_users():
    """Old shared codes become every user's own codes; running it again changes nothing."""
    from app.models.user import User
    from app.models.work_code import WorkCode
    from app.services.work_codes import move_system_codes_to_users
    from tests.conftest import TestingSessionLocal

    with TestingSessionLocal() as db:
        user = User(name="Siirto", surname="Testi", email="siirto@example.com",
                    password_hash="x")
        db.add(user)
        db.flush()
        # The user already has their own code 2; it must be kept, not duplicated
        db.add(WorkCode(code=2, description="Oma kakkonen", user_id=user.id))
        db.add_all([
            WorkCode(code=1, description="Jalkojen poraus/asennus", user_id=None),
            WorkCode(code=2, description="Rungon asennus ja suoristus", user_id=None),
        ])
        db.commit()

        assert move_system_codes_to_users(db) == 2
        assert db.query(WorkCode).filter(WorkCode.user_id.is_(None)).count() == 0
        own = {w.code: w.description for w in
               db.query(WorkCode).filter(WorkCode.user_id == user.id)}
        assert own == {1: "Jalkojen poraus/asennus", 2: "Oma kakkonen"}

        assert move_system_codes_to_users(db) == 0
        assert db.query(WorkCode).filter(WorkCode.user_id == user.id).count() == 2


def test_update_workcode(client, auth_headers):
    wc = _create_workcode(client, auth_headers, code=1003, description="Vanha kuvaus")
    resp = client.put(
        f"/api/workcodes/{wc['id']}",
        json={"description": "Uusi kuvaus"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["description"] == "Uusi kuvaus"
    assert resp.json()["code"] == 1003


def test_update_workcode_code(client, auth_headers):
    wc = _create_workcode(client, auth_headers, code=1004, description="Muutetaan koodi")
    resp = client.put(
        f"/api/workcodes/{wc['id']}",
        json={"code": 1005},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["code"] == 1005


def test_update_workcode_not_found(client, auth_headers):
    resp = client.put(
        "/api/workcodes/999999",
        json={"description": "Ei löydy"},
        headers=auth_headers,
    )
    assert resp.status_code == 404


def test_delete_workcode(client, auth_headers):
    wc = _create_workcode(client, auth_headers, code=1006, description="Poistetaan")
    resp = client.delete(f"/api/workcodes/{wc['id']}", headers=auth_headers)
    assert resp.status_code == 204
    # Should no longer appear in list
    codes = [w["code"] for w in client.get("/api/workcodes", headers=auth_headers).json()]
    assert 1006 not in codes


def test_delete_workcode_not_found(client, auth_headers):
    resp = client.delete("/api/workcodes/999999", headers=auth_headers)
    assert resp.status_code == 404


def test_workcode_isolated_between_users(client, auth_headers):
    """A user must not be able to modify another user's work code."""
    client.post(
        "/api/register",
        json={"name": "Neljäs", "surname": "Käyttäjä", "email": "neljas@example.com", "password": "salasana888", "role": "employee"},
    )
    login2 = client.post("/api/login", json={"email": "neljas@example.com", "password": "salasana888"})
    headers2 = {"Authorization": f"Bearer {login2.json()['access_token']}"}

    wc = _create_workcode(client, auth_headers, code=1007, description="Yksityinen")

    # Other user cannot update it
    resp = client.put(f"/api/workcodes/{wc['id']}", json={"description": "Hakkeroidaan"}, headers=headers2)
    assert resp.status_code == 404

    # Other user cannot delete it
    resp = client.delete(f"/api/workcodes/{wc['id']}", headers=headers2)
    assert resp.status_code == 404


def test_workcodes_unauthenticated(client):
    for method, path in [
        ("GET", "/api/workcodes"),
        ("POST", "/api/workcodes"),
        ("PUT", "/api/workcodes/1"),
        ("DELETE", "/api/workcodes/1"),
    ]:
        resp = client.request(method, path, json={"code": "x", "description": "x"})
        assert resp.status_code == 401, f"{method} {path} should be 401"
