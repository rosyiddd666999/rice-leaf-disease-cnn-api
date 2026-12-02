from fastapi.testclient import TestClient


def test_root_is_public(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "PadiCare AI BFF is Running"}


def test_health_liveness(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_ready_when_dependencies_ok(client, monkeypatch):
    monkeypatch.setattr("routers.health.is_model_loaded", lambda: True)
    monkeypatch.setattr("routers.health.ping", lambda: True)

    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "checks": {"model": True, "database": True},
    }


def test_ready_fails_when_model_missing(client, monkeypatch):
    monkeypatch.setattr("routers.health.is_model_loaded", lambda: False)
    monkeypatch.setattr("routers.health.ping", lambda: True)

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json()["detail"]["checks"]["model"] is False


def test_ready_fails_when_database_down(client, monkeypatch):
    monkeypatch.setattr("routers.health.is_model_loaded", lambda: True)

    def boom():
        raise RuntimeError("db down")

    monkeypatch.setattr("routers.health.ping", boom)

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json()["detail"]["checks"]["database"] is False


def test_metrics_endpoint_exposes_prometheus_text(client):
    client.get("/health")

    response = client.get("/metrics")

    assert response.status_code == 200
    assert "padicare_http_requests_total" in response.text
    assert 'path="/health"' in response.text


def test_ready_is_not_rate_limited(app_factory, monkeypatch):
    monkeypatch.setattr("routers.health.is_model_loaded", lambda: True)
    monkeypatch.setattr("routers.health.ping", lambda: True)
    app = app_factory(rate_limit_enabled=True, rate_limit_requests=1)

    with TestClient(app) as client:
        assert client.get("/ready").status_code == 200
        assert client.get("/ready").status_code == 200
        assert client.get("/ready").status_code == 200
