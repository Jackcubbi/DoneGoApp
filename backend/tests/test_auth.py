import json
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


def _login(client, email):
    token = client.post(
        "/api/login", json={"email": email, "password": "salasana321"}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_update_role(client):
    _register(client, "vaihto@example.com", role="employee")
    h = _login(client, "vaihto@example.com")

    # An existing role is not changed by a plain profile update
    resp = client.patch("/api/me", json={"role": "company"}, headers=h)
    assert resp.status_code == 400
    assert client.get("/api/me", headers=h).json()["role"] == "employee"
    # Sending the same role along with other fields is fine
    assert client.patch("/api/me", json={"role": "employee", "phone": "040"}, headers=h).status_code == 200

    bad = client.post("/api/me/role", json={"role": "company", "password": "vaara"}, headers=h)
    assert bad.status_code == 400 and bad.json()["detail"] == "Invalid password"
    assert client.get("/api/me", headers=h).json()["role"] == "employee"

    # Yritys/Toiminimi need the liability accepted
    resp = client.post("/api/me/role", json={"role": "company", "password": "salasana321"}, headers=h)
    assert resp.status_code == 400 and resp.json()["detail"] == "Liability must be accepted"
    assert client.get("/api/me", headers=h).json()["role"] == "employee"

    resp = client.post("/api/me/role", json={"role": "company", "password": "salasana321", "accept_liability": True},
                       headers=h)
    assert resp.status_code == 200
    assert resp.json()["role"] == "company"
    assert client.get("/api/me", headers=h).json()["role"] == "company"

    assert client.post("/api/me/role", json={"role": "boss", "password": "salasana321"}, headers=h).status_code == 422


def test_role_change_is_audited(client):
    from app.models.admin import AuditLog
    from tests.conftest import TestingSessionLocal

    _register(client, "auditrooli@example.com", role="freelancer")
    h = _login(client, "auditrooli@example.com")
    client.post("/api/me/role", json={"role": "employee", "password": "salasana321"}, headers=h)
    uid = client.get("/api/me", headers=h).json()["id"]
    with TestingSessionLocal() as db:
        row = db.query(AuditLog).filter(AuditLog.action == "role_changed", AuditLog.actor_id == uid).one()
        assert json.loads(row.details) == {"from": "freelancer", "to": "employee"}

    # Becoming Toiminimi records the accepted liability
    client.post("/api/me/role", json={"role": "self_employed", "password": "salasana321", "accept_liability": True},
                headers=h)
    with TestingSessionLocal() as db:
        rows = db.query(AuditLog).filter(AuditLog.action == "role_changed", AuditLog.actor_id == uid).all()
        assert json.loads(rows[-1].details) == {"from": "employee", "to": "self_employed", "liability_accepted": True}


def test_first_role_needs_no_password(client):
    from app.models.user import User
    from tests.conftest import TestingSessionLocal

    _register(client, "eka@example.com", role="employee")
    h = _login(client, "eka@example.com")
    with TestingSessionLocal() as db:  # an old account from before roles existed
        db.query(User).filter(User.email == "eka@example.com").update({"role": None})
        db.commit()
    resp = client.patch("/api/me", json={"role": "freelancer"}, headers=h)
    assert resp.status_code == 200 and resp.json()["role"] == "freelancer"


def test_update_role_requires_auth(client):
    assert client.patch("/api/me", json={"role": "company"}).status_code == 401
