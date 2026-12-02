from tests.conftest import AUTH_HEADERS

PROFILE = {
    "id": 7,
    "name": "Pak Tani",
    "email": "petani@example.com",
    "alamat": "Sleman",
    "latitude": -7.7956,
    "longitude": 110.3695,
}


def test_auth_creates_user_and_returns_profile(client, monkeypatch):
    captured = {}

    def fake_get_or_create(google_id, email, name):
        captured["args"] = (google_id, email, name)
        return 7

    monkeypatch.setattr("routers.profile.get_or_create_user", fake_get_or_create)
    monkeypatch.setattr("routers.profile.get_user_profile", lambda google_id: PROFILE)

    response = client.post(
        "/auth",
        headers=AUTH_HEADERS,
        data={"google_id": "google-123", "email": "petani@example.com", "name": "Pak Tani"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == 7
    assert captured["args"] == ("google-123", "petani@example.com", "Pak Tani")


def test_auth_rejects_invalid_email(client, monkeypatch):
    monkeypatch.setattr("routers.profile.get_or_create_user", lambda *args: 7)
    monkeypatch.setattr("routers.profile.get_user_profile", lambda google_id: PROFILE)

    response = client.post(
        "/auth",
        headers=AUTH_HEADERS,
        data={"google_id": "google-123", "email": "bukan-email", "name": "Pak Tani"},
    )

    assert response.status_code == 422


def test_get_profile_success(client, monkeypatch):
    monkeypatch.setattr("routers.profile.get_user_profile", lambda google_id: PROFILE)

    response = client.get("/profile?google_id=google-123", headers=AUTH_HEADERS)

    assert response.status_code == 200
    assert response.json()["email"] == "petani@example.com"


def test_get_profile_not_found(client, monkeypatch):
    monkeypatch.setattr("routers.profile.get_user_profile", lambda google_id: None)

    response = client.get("/profile?google_id=missing", headers=AUTH_HEADERS)

    assert response.status_code == 404


def test_update_profile_success(client, monkeypatch):
    captured = {}

    def fake_update(google_id, alamat, latitude, longitude):
        captured["args"] = (google_id, alamat, latitude, longitude)
        return PROFILE

    monkeypatch.setattr("routers.profile.update_user_profile", fake_update)

    response = client.post(
        "/profile",
        headers=AUTH_HEADERS,
        data={
            "google_id": "google-123",
            "alamat": "Sleman",
            "latitude": -7.7956,
            "longitude": 110.3695,
        },
    )

    assert response.status_code == 200
    assert captured["args"] == ("google-123", "Sleman", -7.7956, 110.3695)


def test_update_profile_not_found(client, monkeypatch):
    monkeypatch.setattr("routers.profile.update_user_profile", lambda *args: None)

    response = client.post(
        "/profile",
        headers=AUTH_HEADERS,
        data={"google_id": "missing"},
    )

    assert response.status_code == 404


def test_profile_requires_api_key(client):
    response = client.get("/profile?google_id=google-123")

    assert response.status_code == 401
