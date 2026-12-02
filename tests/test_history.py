from datetime import datetime

from tests.conftest import AUTH_HEADERS


def _row():
    return {
        "id": 1,
        "user_id": 7,
        "user_name": "Pak Tani",
        "image_name": "daun.png",
        "predicted_class": "leaf_blast",
        "confidence": 91.5,
        "feedback": "Saran teknis.",
        "alamat": "Sleman",
        "latitude": -7.7956,
        "longitude": 110.3695,
        "created_at": datetime(2026, 1, 2, 3, 4, 5),
    }


def test_history_maps_rows(client, monkeypatch):
    monkeypatch.setattr("routers.history.fetch_history_by_user", lambda user_id=None: [_row()])

    response = client.get("/history", headers=AUTH_HEADERS)

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": 1,
            "user_id": 7,
            "user_name": "Pak Tani",
            "image_url": "https://storage.test/uploads/daun.png",
            "predicted_class": "leaf_blast",
            "confidence": 91.5,
            "feedback": "Saran teknis.",
            "alamat": "Sleman",
            "latitude": -7.7956,
            "longitude": 110.3695,
            "created_at": "2026-01-02 03:04:05",
        }
    ]


def test_history_filters_by_user(client, monkeypatch):
    captured = {}

    def fake_fetch(user_id=None):
        captured["user_id"] = user_id
        return []

    monkeypatch.setattr("routers.history.fetch_history_by_user", fake_fetch)

    response = client.get("/history?user_id=7", headers=AUTH_HEADERS)

    assert response.status_code == 200
    assert captured["user_id"] == 7


def test_history_rejects_invalid_user_id(client, monkeypatch):
    monkeypatch.setattr("routers.history.fetch_history_by_user", lambda user_id=None: [])

    response = client.get("/history?user_id=0", headers=AUTH_HEADERS)

    assert response.status_code == 422


def test_history_database_failure_returns_500(client, monkeypatch):
    def boom(user_id=None):
        raise RuntimeError("db down")

    monkeypatch.setattr("routers.history.fetch_history_by_user", boom)

    response = client.get("/history", headers=AUTH_HEADERS)

    assert response.status_code == 500
    assert response.json()["detail"] == "Gagal mengambil riwayat."
