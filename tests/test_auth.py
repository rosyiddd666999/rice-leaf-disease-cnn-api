from tests.conftest import AUTH_HEADERS


def test_missing_api_key_is_rejected(client, monkeypatch):
    monkeypatch.setattr("routers.history.fetch_history_by_user", lambda user_id=None: [])

    response = client.get("/history")

    assert response.status_code == 401


def test_wrong_api_key_is_rejected(client, monkeypatch):
    monkeypatch.setattr("routers.history.fetch_history_by_user", lambda user_id=None: [])

    response = client.get("/history", headers={"X-API-Key": "salah"})

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or missing API Key"


def test_correct_api_key_is_accepted(client, monkeypatch):
    monkeypatch.setattr("routers.history.fetch_history_by_user", lambda user_id=None: [])

    response = client.get("/history", headers=AUTH_HEADERS)

    assert response.status_code == 200
    assert response.json() == []
