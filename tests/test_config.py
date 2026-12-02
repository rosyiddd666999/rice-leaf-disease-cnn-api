import pytest
from pydantic import ValidationError

from config import Settings


def test_api_key_is_required():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, api_key="")


def test_cors_origins_are_parsed():
    settings = Settings(_env_file=None, api_key="key", cors_origins="https://a.test, https://b.test")

    assert settings.cors_origin_list == ["https://a.test", "https://b.test"]


def test_wildcard_cors():
    settings = Settings(_env_file=None, api_key="key", cors_origins="*")

    assert settings.cors_origin_list == ["*"]


def test_allowed_image_types_are_normalized():
    settings = Settings(_env_file=None, api_key="key", allowed_image_types="IMAGE/PNG, image/jpeg")

    assert settings.allowed_image_types_set == {"image/png", "image/jpeg"}


def test_rate_limit_values_must_be_positive():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, api_key="key", rate_limit_requests=0)
