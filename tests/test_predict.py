from tests.conftest import AUTH_HEADERS, make_image_bytes


def _post_predict(client, payload, image_file):
    return client.post(
        "/predict",
        headers=AUTH_HEADERS,
        data=payload,
        files={"file": image_file},
    )


def test_predict_success(client, predict_payload, image_file, predict_mocks):
    response = _post_predict(client, predict_payload, image_file)

    assert response.status_code == 200
    body = response.json()
    assert body["predicted_class"] == "leaf_blast"
    assert body["confidence"] == 91.5
    assert body["feedback"] == "Saran teknis."
    assert body["image_url"] == "https://storage.test/uploads/saved_daun.png"
    assert predict_mocks["saved"][0][0][0] == 7


def test_upload_failure_is_non_fatal(client, predict_payload, image_file, predict_mocks, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("cpanel down")

    monkeypatch.setattr("routers.predict.upload_to_minio", boom)

    response = _post_predict(client, predict_payload, image_file)

    assert response.status_code == 200
    assert response.json()["image_url"] == "https://storage.test/uploads/daun.png"


def test_database_save_failure_is_non_fatal(client, predict_payload, image_file, predict_mocks, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("db down")

    monkeypatch.setattr("routers.predict.save_prediction", boom)

    response = _post_predict(client, predict_payload, image_file)

    assert response.status_code == 200


def test_model_failure_returns_500(client, predict_payload, image_file, predict_mocks, monkeypatch):
    def boom(content):
        raise RuntimeError("model error")

    monkeypatch.setattr("routers.predict.predict_image", boom)

    response = _post_predict(client, predict_payload, image_file)

    assert response.status_code == 500
    assert response.json()["detail"] == "Gagal memproses gambar."


def test_user_creation_failure_returns_500(client, predict_payload, image_file, predict_mocks, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("db down")

    monkeypatch.setattr("routers.predict.get_or_create_user", boom)

    response = _post_predict(client, predict_payload, image_file)

    assert response.status_code == 500
    assert response.json()["detail"] == "Gagal memproses prediksi atau data pengguna."


def test_upload_uses_sanitized_filename(client, predict_payload, predict_mocks):
    image_file = ("../../evil name.png", make_image_bytes(), "image/png")

    response = _post_predict(client, predict_payload, image_file)

    assert response.status_code == 200
    assert predict_mocks["uploads"][0][0] == "evil_name.png"


def test_unknown_class_returns_early_without_saving(client, predict_payload, image_file, predict_mocks, monkeypatch):
    monkeypatch.setattr(
        "routers.predict.predict_image",
        lambda content: {
            "predicted_class": "unknown",
            "confidence": 40.0,
            "all_probabilities": {"unknown": 40.0},
        },
    )

    response = _post_predict(client, predict_payload, image_file)

    assert response.status_code == 200
    assert response.json()["predicted_class"] == "unknown"
    assert "tidak mendeteksi" in response.json()["feedback"]
    assert predict_mocks["saved"] == []
    assert predict_mocks["uploads"]
