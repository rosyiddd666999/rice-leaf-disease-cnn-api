from fastapi.testclient import TestClient

from tests.conftest import AUTH_HEADERS


def test_rate_limit_returns_429_after_limit(app_factory, monkeypatch):
    monkeypatch.setattr("routers.history.fetch_history_by_user", lambda user_id=None: [])
    app = app_factory(
        rate_limit_enabled=True,
        rate_limit_requests=2,
        rate_limit_window_seconds=60,
    )

    with TestClient(app) as client:
        first = client.get("/history", headers=AUTH_HEADERS)
        second = client.get("/history", headers=AUTH_HEADERS)
        third = client.get("/history", headers=AUTH_HEADERS)

    assert first.status_code == 200
    assert second.status_code == 200
    assert third.status_code == 429
    assert "Retry-After" in third.headers
    assert third.json()["detail"].startswith("Terlalu banyak permintaan")
    assert third.json()["request_id"]


def test_health_and_metrics_are_exempt_from_rate_limit(app_factory, monkeypatch):
    monkeypatch.setattr("routers.health.is_model_loaded", lambda: True)
    monkeypatch.setattr("routers.health.ping", lambda: True)
    app = app_factory(
        rate_limit_enabled=True,
        rate_limit_requests=1,
        rate_limit_window_seconds=60,
    )

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/health").status_code == 200
        assert client.get("/metrics").status_code == 200


def test_rate_limit_disabled_allows_many_requests(app_factory, monkeypatch):
    monkeypatch.setattr("routers.history.fetch_history_by_user", lambda user_id=None: [])
    app = app_factory(rate_limit_enabled=False, rate_limit_requests=1)

    with TestClient(app) as client:
        for _ in range(5):
            assert client.get("/history", headers=AUTH_HEADERS).status_code == 200
