"""DB 접속"""
import os

import psycopg


def connect() -> psycopg.Connection:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("환경변수 DATABASE_URL이 없습니다. .env를 만들고 uv run --env-file .env 로 실행하세요.")
    return psycopg.connect(url)


def fetch_geojson(sql: str, params: dict) -> dict:
    """GeoJSON 한 덩어리를 돌려주는 SQL을 실행한다."""
    with connect() as conn:
        return conn.execute(sql, params).fetchone()[0]
