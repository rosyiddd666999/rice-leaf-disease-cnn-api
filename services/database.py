import json
from contextlib import contextmanager
from typing import Iterator, Optional

import psycopg2
import psycopg2.extras

from config import get_settings


def _require_db_settings() -> dict:
    settings = get_settings()
    values = {
        "host": settings.db_host,
        "port": settings.db_port,
        "user": settings.db_user,
        "password": settings.db_password,
        "dbname": settings.db_name,
    }
    missing = [key.upper() for key, value in values.items() if not value]
    if missing:
        raise RuntimeError(f"Konfigurasi database belum lengkap: {', '.join(missing)}")
    return values


@contextmanager
def _connection() -> Iterator["psycopg2.extensions.connection"]:
    settings = get_settings()
    conn = psycopg2.connect(
        **_require_db_settings(),
        connect_timeout=settings.db_connect_timeout,
    )
    try:
        yield conn
    finally:
        conn.close()


def ping() -> bool:
    with _connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        finally:
            cursor.close()
    return True


def get_or_create_user(google_id: str, email: str, name: str) -> int:
    with _connection() as conn:
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        try:
            cursor.execute(
                """
                INSERT INTO users (google_id, email, name)
                VALUES (%s, %s, %s)
                ON CONFLICT (email) DO NOTHING
                """,
                (google_id, email, name),
            )
            conn.commit()

            cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            user = cursor.fetchone()
            if not user:
                raise RuntimeError("Gagal membuat atau menemukan user.")
            return int(user["id"])
        finally:
            cursor.close()


def save_prediction(
    user_id: int,
    image_name: str,
    result: dict,
    feedback: str,
    alamat: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
) -> None:
    with _connection() as conn:
        cursor = conn.cursor()
        try:
            query = """INSERT INTO history_prediksi
                       (user_id, image_name, predicted_class, confidence, all_probabilities, feedback, alamat, latitude, longitude)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"""
            cursor.execute(
                query,
                (
                    user_id,
                    image_name,
                    result["predicted_class"],
                    result["confidence"],
                    json.dumps(result["all_probabilities"]),
                    feedback,
                    alamat,
                    latitude,
                    longitude,
                ),
            )
            conn.commit()
        finally:
            cursor.close()


def fetch_history_by_user(user_id: Optional[int] = None) -> list[dict]:
    with _connection() as conn:
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        try:
            query = """
                SELECT h.*, u.name as user_name
                FROM history_prediksi h
                JOIN users u ON h.user_id = u.id
            """
            if user_id:
                query += " WHERE u.google_id = %s ORDER BY h.created_at DESC"
                cursor.execute(query, (str(user_id),))
            else:
                query += " ORDER BY h.created_at DESC"
                cursor.execute(query)

            return cursor.fetchall()
        finally:
            cursor.close()


def get_user_profile(google_id: str) -> Optional[dict]:
    with _connection() as conn:
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        try:
            cursor.execute(
                """
                SELECT id, name, email, alamat, latitude, longitude
                FROM users
                WHERE google_id = %s
                """,
                (google_id,),
            )
            return cursor.fetchone()
        finally:
            cursor.close()


def update_user_profile(
    google_id: str,
    alamat: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
) -> Optional[dict]:
    with _connection() as conn:
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        try:
            cursor.execute(
                """
                UPDATE users
                SET alamat = %s, latitude = %s, longitude = %s
                WHERE google_id = %s
                RETURNING id, name, email, alamat, latitude, longitude
                """,
                (alamat, latitude, longitude, google_id),
            )
            conn.commit()
            return cursor.fetchone()
        finally:
            cursor.close()
