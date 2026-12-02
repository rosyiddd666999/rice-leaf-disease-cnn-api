def test_request_id_is_generated(client):
    response = client.get("/health")

    assert response.headers["X-Request-ID"]
    assert "X-Process-Time-Ms" in response.headers


def test_incoming_request_id_is_preserved(client):
    response = client.get("/health", headers={"X-Request-ID": "req-abc-123"})

    assert response.headers["X-Request-ID"] == "req-abc-123"


def test_error_response_contains_request_id(client):
    response = client.get("/history", headers={"X-API-Key": "salah"})

    assert response.status_code == 401
    assert response.json()["request_id"] == response.headers["X-Request-ID"]


def test_metrics_count_requests(client):
    client.get("/health")
    client.get("/health")

    metrics = client.get("/metrics").text

    assert "padicare_http_requests_total" in metrics
    assert 'path="/health"' in metrics
