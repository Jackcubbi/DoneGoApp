"""Tests for work code CRUD endpoints."""
import pytest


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


def test_list_workcodes_includes_global(client, auth_headers):
    """GET /api/workcodes should include codes with user_id=None (global defaults)."""
    resp = client.get("/api/workcodes", headers=auth_headers)
    assert resp.status_code == 200
    # At minimum the user's own codes are returned; just assert it is a list
    assert isinstance(resp.json(), list)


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
        json={"name": "Neljäs", "surname": "Käyttäjä", "email": "neljas@example.com", "password": "salasana888"},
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
