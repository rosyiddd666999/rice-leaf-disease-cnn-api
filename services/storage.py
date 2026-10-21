# services/storage.py
import os
import requests
import datetime
import hashlib
import hmac
import uuid

def _sign(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode('utf-8'), hashlib.sha256).digest()

def _get_signature_key(key: str, date_stamp: str, region_name: str, service_name: str) -> bytes:
    k_date = _sign(('AWS4' + key).encode('utf-8'), date_stamp)
    k_region = _sign(k_date, region_name)
    k_service = _sign(k_region, service_name)
    k_signing = _sign(k_service, 'aws4_request')
    return k_signing

def upload_to_minio(filename: str, content: bytes, content_type: str) -> str:
    endpoint = os.getenv("MINIO_ENDPOINT", "storage-minio:9000")
    bucket = os.getenv("MINIO_BUCKET", "rld-storage")
    access_key = os.getenv("MINIO_ACCESS_KEY")
    secret_key = os.getenv("MINIO_SECRET_KEY")
    region = os.getenv("MINIO_REGION", "us-east-1")
    is_secure = os.getenv("MINIO_SECURE", "false").lower() == "true"

    ext = os.path.splitext(filename)[1]
    unique_filename = f"{uuid.uuid4().hex}{ext}"

    if not access_key or not secret_key:
        print("[MinIO Error] MINIO_ACCESS_KEY or MINIO_SECRET_KEY not set")
        return unique_filename

    t = datetime.datetime.now(datetime.timezone.utc)
    amz_date = t.strftime('%Y%m%dT%H%M%SZ')
    date_stamp = t.strftime('%Y%m%d')

    protocol = "https" if is_secure else "http"
    url = f"{protocol}://{endpoint}/{bucket}/{unique_filename}"
    host = endpoint
    payload_hash = hashlib.sha256(content).hexdigest()

    canonical_headers = (
        f"content-type:{content_type}\n"
        f"host:{host}\n"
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

    signing_key = _get_signature_key(secret_key, date_stamp, region, "s3")
    signature = hmac.new(signing_key, string_to_sign.encode('utf-8'), hashlib.sha256).hexdigest()

    authorization_header = (
        f"{algorithm} Credential={access_key}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )

    headers = {
        "Content-Type": content_type,
        "Host": host,
        "x-amz-date": amz_date,
        "x-amz-content-sha256": payload_hash,
        "Authorization": authorization_header
    }

    try:
        res = requests.put(url, data=content, headers=headers, timeout=10)
        if res.status_code in (200, 201):
            print(f"[MinIO] Upload Sukses: {unique_filename}")
            return unique_filename
        print(f"[MinIO Error {res.status_code}]: {res.text}")
    except Exception as e:
        print(f"[MinIO Exception]: {e}")

    return unique_filename