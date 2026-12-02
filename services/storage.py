import datetime
import hashlib
import hmac
import os
import re
import uuid

import requests

from config import get_settings
from core.logging import get_logger

logger = get_logger(__name__)

_UNSAFE_FILENAME = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_filename(filename: str | None) -> str:
    name = os.path.basename(filename or "upload")
    name = _UNSAFE_FILENAME.sub("_", name).strip("._")
    return name[:255] or "upload"


def _sign(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def _get_signature_key(key: str, date_stamp: str, region: str, service: str) -> bytes:
    k_date = _sign(("AWS4" + key).encode("utf-8"), date_stamp)
    k_region = _sign(k_date, region)
    k_service = _sign(k_region, service)
    return _sign(k_service, "aws4_request")


def upload_to_minio(filename: str, content: bytes, content_type: str | None) -> str:
    """Upload to MinIO using AWS Signature V4. Returns the stored object name."""
    settings = get_settings()
    safe_name = sanitize_filename(filename)
    extension = os.path.splitext(safe_name)[1]
    unique_filename = f"{uuid.uuid4().hex}{extension}"

    if not settings.minio_access_key or not settings.minio_secret_key:
        logger.warning("MINIO_ACCESS_KEY/MINIO_SECRET_KEY tidak diset, upload dilewati.")
        return unique_filename

    now = datetime.datetime.now(datetime.timezone.utc)
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = now.strftime("%Y%m%d")
    protocol = "https" if settings.minio_secure else "http"
    endpoint = settings.minio_endpoint
    bucket = settings.minio_bucket
    region = settings.minio_region
    content_type = content_type or "application/octet-stream"

    url = f"{protocol}://{endpoint}/{bucket}/{unique_filename}"
    payload_hash = hashlib.sha256(content).hexdigest()

    canonical_headers = (
        f"content-type:{content_type}\n"
        f"host:{endpoint}\n"
        f"x-amz-content-sha256:{payload_hash}\n"
        f"x-amz-date:{amz_date}\n"
    )
    signed_headers = "content-type;host;x-amz-content-sha256;x-amz-date"
    canonical_request = (
        f"PUT\n/{bucket}/{unique_filename}\n\n"
        f"{canonical_headers}\n"
        f"{signed_headers}\n"
        f"{payload_hash}"
    )

    algorithm = "AWS4-HMAC-SHA256"
    credential_scope = f"{date_stamp}/{region}/s3/aws4_request"
    string_to_sign = (
        f"{algorithm}\n{amz_date}\n{credential_scope}\n"
        f"{hashlib.sha256(canonical_request.encode('utf-8')).hexdigest()}"
    )

    signing_key = _get_signature_key(
        settings.minio_secret_key, date_stamp, region, "s3"
    )
    signature = hmac.new(
        signing_key, string_to_sign.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    authorization = (
        f"{algorithm} Credential={settings.minio_access_key}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )

    headers = {
        "Content-Type": content_type,
        "Host": endpoint,
        "x-amz-date": amz_date,
        "x-amz-content-sha256": payload_hash,
        "Authorization": authorization,
    }

    try:
        response = requests.put(
            url,
            data=content,
            headers=headers,
            timeout=settings.minio_timeout,
        )
        if response.status_code in (200, 201):
            logger.info("Upload MinIO sukses", extra={"event": "upload"})
            return unique_filename
        logger.warning(
            "Upload MinIO gagal dengan status %s",
            response.status_code,
            extra={"event": "upload"},
        )
    except Exception:
        logger.exception("Upload MinIO gagal, memakai nama file yang dihasilkan.")

    return unique_filename
