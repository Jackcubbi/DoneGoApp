"""Tests for authentication endpoints: register, login, /me."""


def test_register_success(client):
    resp = client.post(
        "/api/register",
        json={
            "name": "Anna",
            "surname": "Mäkinen",
            "email": "anna@example.com",
            "password": "vahvaSalasana1",
            "role": "company",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "anna@example.com"
    assert "password" not in data
    assert "password_hash" not in data


def test_register_duplicate_email(client, registered_user):
    resp = client.post(
        "/api/register",
        json={
            "name": "Toinen",
            "surname": "Henkilö",
            "email": registered_user["email"],
            "password": "toinenSalasana1",
            "role": "freelancer",
        },
    )
    assert resp.status_code == 400


def test_login_success(client, registered_user):
    resp = client.post(
        "/api/login",
        json={
            "email": registered_user["email"],
            "password": registered_user["password"],
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password(client, registered_user):
    resp = client.post(
        "/api/login",
        json={"email": registered_user["email"], "password": "väärä"},
    )
    assert resp.status_code == 401


def test_login_unknown_email(client):
    resp = client.post(
        "/api/login",
        json={"email": "olematon@example.com", "password": "salasana"},
    )
    assert resp.status_code == 401


def test_me_authenticated(client, auth_headers, registered_user):
    resp = client.get("/api/me", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == registered_user["email"]
    assert data["name"] == registered_user["name"]


def test_me_unauthenticated(client):
    resp = client.get("/api/me")
    assert resp.status_code == 401


def test_me_invalid_token(client):
    resp = client.get("/api/me", headers={"Authorization": "Bearer invalid.token.here"})
    assert resp.status_code == 401


def _register(client, email, **extra):
    body = {"name": "Rooli", "surname": "Testi", "email": email, "password": "salasana321"}
    body.update(extra)
    return client.post("/api/register", json=body)


def test_register_stores_role(client):
    resp = _register(client, "rooli@example.com", role="light_entrepreneur")
    assert resp.status_code == 201
    assert resp.json()["role"] == "light_entrepreneur"


def test_register_requires_role(client):
    assert _register(client, "eirooli@example.com").status_code == 422


def test_register_rejects_unknown_role(client):
    assert _register(client, "huono@example.com", role="boss").status_code == 422


def test_me_returns_role(client, auth_headers):
    assert client.get("/api/me", headers=auth_headers).json()["role"] == "self_employed"


def test_update_role(client):
    _register(client, "vaihto@example.com", role="employee")
    token = client.post(
        "/api/login", json={"email": "vaihto@example.com", "password": "salasana321"}
    ).json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}

    resp = client.patch("/api/me", json={"role": "company"}, headers=h)
    assert resp.status_code == 200
    assert resp.json()["role"] == "company"
    assert client.get("/api/me", headers=h).json()["role"] == "company"

    assert client.patch("/api/me", json={"role": "boss"}, headers=h).status_code == 422


def test_update_role_requires_auth(client):
    assert client.patch("/api/me", json={"role": "company"}).status_code == 401
