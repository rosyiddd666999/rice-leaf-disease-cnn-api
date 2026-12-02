from fastapi.testclient import TestClient

from tests.conftest import AUTH_HEADERS, make_image_bytes


def _post_predict(client, payload, image_file):
    return client.post(
        "/predict",
        headers=AUTH_HEADERS,
        data=payload,
        files={"file": image_file},
    )


def test_invalid_email_is_rejected(client, predict_payload, image_file, predict_mocks):
    predict_payload["email"] = "bukan-email"

    response = _post_predict(client, predict_payload, image_file)

    assert response.status_code == 422


def test_missing_required_field_is_rejected(client, predict_payload, image_file, predict_mocks):
    predict_payload.pop("name")

    response = _post_predict(client, predict_payload, image_file)

    assert response.status_code == 422


def test_empty_file_is_rejected(client, predict_payload, predict_mocks):
    response = _post_predict(client, predict_payload, ("daun.png", b"", "image/png"))

    assert response.status_code == 400


def test_unsupported_content_type_is_rejected(client, predict_payload, predict_mocks):
    response = _post_predict(
        client, predict_payload, ("daun.txt", make_image_bytes(), "text/plain")
    )

    assert response.status_code == 415


def test_corrupt_image_is_rejected(client, predict_payload, predict_mocks):
    response = _post_predict(client, predict_payload, ("daun.png", b"bukan gambar", "image/png"))

    assert response.status_code == 400


def test_oversized_file_is_rejected(app_factory, predict_payload, predict_mocks):
    app = app_factory(max_upload_bytes=10)

    with TestClient(app) as client:
        response = _post_predict(client, predict_payload, ("daun.png", make_image_bytes(), "image/png"))

    assert response.status_code == 413


def test_missing_file_is_rejected(client, predict_payload, predict_mocks):
    response = client.post("/predict", headers=AUTH_HEADERS, data=predict_payload)

    assert response.status_code == 422
