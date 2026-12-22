"""Tests for project CRUD endpoints."""


# ── helpers ───────────────────────────────────────────────────────────────────

def _create_project(client, headers, name="Testiprojekti", code="P001"):
    resp = client.post(
        "/api/projects",
        json={"name": name, "project_code": code},
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


# ── CRUD ──────────────────────────────────────────────────────────────────────

def test_create_project(client, auth_headers):
    project = _create_project(client, auth_headers, name="Kerrostalo A", code="KA-01")
    assert project["name"] == "Kerrostalo A"
    assert project["project_code"] == "KA-01"
    assert "id" in project


def test_create_project_with_all_fields(client, auth_headers):
    resp = client.post(
        "/api/projects",
        json={
            "name": "Toimisto B",
            "project_code": "TB-02",
            "address": "Mannerheimintie 1, Helsinki",
            "general_company": "Rakenne Oy",
            "employer": "Tilaaja Oy",
        },
        headers=auth_headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["address"] == "Mannerheimintie 1, Helsinki"
    assert data["general_company"] == "RAKENNE OY"  # main contractor in capitals
    assert data["employer"] == "Tilaaja Oy"


def test_list_projects_empty(client, auth_headers):
    # Register a fresh user so the list is empty
    client.post(
        "/api/register",
        json={"name": "Tyhjä", "surname": "Lista", "email": "tyhja@example.com", "password": "salasana999", "role": "employee"},
    )
    login = client.post("/api/login", json={"email": "tyhja@example.com", "password": "salasana999"})
    h = {"Authorization": f"Bearer {login.json()['access_token']}"}
    resp = client.get("/api/projects", headers=h)
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_projects(client, auth_headers):
    _create_project(client, auth_headers, name="Lista 1", code="L1")
    _create_project(client, auth_headers, name="Lista 2", code="L2")
    resp = client.get("/api/projects", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 2
    names = [p["name"] for p in data]
    assert "Lista 1" in names
    assert "Lista 2" in names


def test_update_project(client, auth_headers):
    project = _create_project(client, auth_headers, name="Vanha nimi", code="VN-01")
    resp = client.put(
        f"/api/projects/{project['id']}",
        json={"name": "Uusi nimi", "project_code": "UN-01"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "Uusi nimi"
    assert resp.json()["project_code"] == "UN-01"

    # The main contractor is saved in capitals on edit too; empty stays empty
    resp = client.put(f"/api/projects/{project['id']}", json={"general_company": "  Peab  "}, headers=auth_headers)
    assert resp.json()["general_company"] == "PEAB"
    resp = client.put(f"/api/projects/{project['id']}", json={"general_company": " "}, headers=auth_headers)
    assert resp.json()["general_company"] is None


def test_update_project_partial(client, auth_headers):
    project = _create_project(client, auth_headers, name="Osittainen", code="OS-01")
    resp = client.put(
        f"/api/projects/{project['id']}",
        json={"name": "Muutettu"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "Muutettu"
    assert resp.json()["project_code"] == "OS-01"


def test_update_project_not_found(client, auth_headers):
    resp = client.put(
        "/api/projects/999999",
        json={"name": "Ei ole"},
        headers=auth_headers,
    )
    assert resp.status_code == 404


def test_delete_project(client, auth_headers):
    project = _create_project(client, auth_headers, name="Poistetaan", code="PO-01")
    resp = client.delete(f"/api/projects/{project['id']}", headers=auth_headers)
    assert resp.status_code == 204
    # Deleted project should no longer appear in list
    projects = client.get("/api/projects", headers=auth_headers).json()
    ids = [p["id"] for p in projects]
    assert project["id"] not in ids


def test_delete_project_not_found(client, auth_headers):
    resp = client.delete("/api/projects/999999", headers=auth_headers)
    assert resp.status_code == 404


def test_projects_isolated_between_users(client, auth_headers):
    """Projects must not be visible to other users."""
    client.post(
        "/api/register",
        json={"name": "Kolmas", "surname": "Käyttäjä", "email": "kolmas@example.com", "password": "salasana777", "role": "employee"},
    )
    login2 = client.post("/api/login", json={"email": "kolmas@example.com", "password": "salasana777"})
    headers2 = {"Authorization": f"Bearer {login2.json()['access_token']}"}

    project = _create_project(client, auth_headers, name="Salainen projekti", code="SP-01")

    # Other user's list should not contain this project
    resp = client.get("/api/projects", headers=headers2)
    ids = [p["id"] for p in resp.json()]
    assert project["id"] not in ids

    # Other user cannot update it
    resp = client.put(
        f"/api/projects/{project['id']}",
        json={"name": "Yritys muuttaa"},
        headers=headers2,
    )
    assert resp.status_code == 404

    # Other user cannot delete it
    resp = client.delete(f"/api/projects/{project['id']}", headers=headers2)
    assert resp.status_code == 404


def test_projects_unauthenticated(client):
    for method, path in [
        ("GET", "/api/projects"),
        ("POST", "/api/projects"),
        ("PUT", "/api/projects/1"),
        ("DELETE", "/api/projects/1"),
    ]:
        resp = client.request(method, path, json={"name": "x", "project_code": "x"})
        assert resp.status_code == 401, f"{method} {path} should be 401"
