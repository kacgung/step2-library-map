"""data/libraries.csv(CP949)를 PostGIS의 library 테이블로 적재한다.

실행: uv run --env-file .env python db/load_libraries.py
"""
import csv
import os
from pathlib import Path

import psycopg

CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "libraries.csv"


def to_float(text: str) -> float | None:
    try:
        value = float(text.strip())
    except (ValueError, AttributeError):
        return None
    return value if value != 0 else None


def main() -> None:
    rows, skipped = [], 0
    with open(CSV_PATH, encoding="cp949", newline="") as f:
        for r in csv.DictReader(f):
            lat, lon = to_float(r["위도"]), to_float(r["경도"])
            if lat is None or lon is None:
                skipped += 1
                continue
            rows.append((r["도서관명"], r["시도명"], r["시군구명"], r["도서관유형"], lon, lat))

    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS postgis")
        conn.execute("DROP TABLE IF EXISTS library")
        conn.execute(
            """
            CREATE TABLE library (
                id serial PRIMARY KEY,
                name text NOT NULL,
                sido text,
                sigungu text,
                lib_type text,
                geom geometry(Point, 4326) NOT NULL
            )
            """
        )
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO library (name, sido, sigungu, lib_type, geom) "
                "VALUES (%s, %s, %s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326))",  # (경도, 위도) 순서
                rows,
            )
        conn.execute((Path(__file__).resolve().parent / "indexes.sql").read_text(encoding="utf-8"))
        total = conn.execute("SELECT count(*) FROM library").fetchone()[0]

    print(f"적재: {total}건, 건너뜀(위도·경도 없음 또는 0): {skipped}건")


if __name__ == "__main__":
    main()
