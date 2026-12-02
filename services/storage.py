import os
import re

import requests

from config import get_settings
from core.logging import get_logger

logger = get_logger(__name__)

_UNSAFE_FILENAME = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_filename(filename: str | None) -> str:
    name = os.path.basename(filename or "upload")
    name = _UNSAFE_FILENAME.sub("_", name).strip("._")
    return name[:255] or "upload"


def upload_to_cpanel(filename: str, content: bytes, content_type: str | None) -> str:
    """Upload to cPanel storage. Returns the saved filename, or the original on failure."""
    settings = get_settings()
    safe_name = sanitize_filename(filename)

    if not settings.cpanel_upload_url:
        logger.warning("CPANEL_UPLOAD_URL tidak diset, memakai nama file asli.")
        return safe_name

    try:
        response = requests.post(
            settings.cpanel_upload_url,
            files={
                "file": (
                    safe_name,
                    content,
                    content_type or "application/octet-stream",
                )
            },
            timeout=settings.cpanel_upload_timeout,
        )
        if response.status_code == 200:
            saved_name = response.json().get("file_name", safe_name)
            logger.info("Upload cPanel sukses", extra={"event": "upload"})
            return saved_name

        logger.warning(
            "Upload cPanel gagal dengan status %s",
            response.status_code,
            extra={"event": "upload"},
        )
        return safe_name
    except requests.exceptions.Timeout:
        logger.warning("Upload cPanel timeout, memakai nama file asli.")
        return safe_name
    except requests.exceptions.ConnectionError:
        logger.warning("Koneksi ke cPanel gagal, memakai nama file asli.")
        return safe_name
    except Exception:
        logger.exception("Error tidak terduga saat upload, memakai nama file asli.")
        return safe_name
