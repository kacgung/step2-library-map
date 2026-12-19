"""도서관 찾기 API

실행: uv run --env-file .env uvicorn api.main:app --reload
"""
import os

import psycopg
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

DATABASE_URL = os.environ.get("DATABASE_URL")
MAX_FEATURES = 1000

app = FastAPI(title="우리 동네 공공도서관 찾기 API")

# web/index.html(다른 포트, 또는 file://)에서 부를 수 있게 허용
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"], allow_headers=["*"])


def connect() -> psycopg.Connection:
    if not DATABASE_URL:
        raise RuntimeError("환경변수 DATABASE_URL이 없습니다. .env를 만들고 uv run --env-file .env 로 실행하세요.")
    return psycopg.connect(DATABASE_URL)


def parse_bbox(bbox: str) -> dict:
    """'minx,miny,maxx,maxy'(경도·위도)를 검사해 dict로 바꾼다. 잘못되면 422."""
    try:
        minx, miny, maxx, maxy = (float(v) for v in bbox.split(","))
    except ValueError:
        raise HTTPException(422, "bbox는 minx,miny,maxx,maxy 네 개의 숫자여야 합니다")
    if not (-180 <= minx < maxx <= 180 and -90 <= miny < maxy <= 90):
        raise HTTPException(422, "bbox 범위가 잘못되었습니다 (경도 -180–180, 위도 -90–90, min < max)")
    return {"minx": minx, "miny": miny, "maxx": maxx, "maxy": maxy}


@app.get("/health")
def health():
    return {"status": "ok"}


LIBRARIES_IN_BBOX = """
SELECT json_build_object(
  'type', 'FeatureCollection',
  'features', coalesce(json_agg(json_build_object(
      'type', 'Feature',
      'geometry', ST_AsGeoJSON(geom)::json,
      'properties', json_build_object('id', id, 'name', name, 'lib_type', lib_type)
  )), '[]'::json)
)
FROM (
  SELECT id, name, lib_type, geom FROM library
  WHERE geom && ST_MakeEnvelope(%(minx)s, %(miny)s, %(maxx)s, %(maxy)s, 4326)
  LIMIT %(limit)s
) t
"""


@app.get("/libraries")
def libraries(bbox: str = Query(..., description="minx,miny,maxx,maxy (EPSG:4326 경도·위도)",
                                examples=["126.9,37.5,127.1,37.6"])):
    params = parse_bbox(bbox) | {"limit": MAX_FEATURES}
    with connect() as conn:
        return conn.execute(LIBRARIES_IN_BBOX, params).fetchone()[0]
