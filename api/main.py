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


LIBRARIES_NEAR = """
SELECT json_build_object(
  'type', 'FeatureCollection',
  'features', coalesce(json_agg(json_build_object(
      'type', 'Feature',
      'geometry', ST_AsGeoJSON(geom)::json,
      'properties', json_build_object('id', id, 'name', name, 'lib_type', lib_type, 'distance_m', distance_m)
  ) ORDER BY distance_m), '[]'::json)
)
FROM (
  SELECT id, name, lib_type, geom,
         round(ST_Distance(geom::geography, p.g))::int AS distance_m
  FROM library,
       (SELECT ST_SetSRID(ST_MakePoint(%(lon)s, %(lat)s), 4326)::geography AS g) p   -- (경도, 위도)
  WHERE ST_DWithin(geom::geography, p.g, %(r)s)   -- geography: 미터 단위
  ORDER BY distance_m
  LIMIT %(limit)s
) t
"""


@app.get("/libraries/near")
def libraries_near(lon: float = Query(..., ge=-180, le=180, description="경도", examples=[126.978]),
                   lat: float = Query(..., ge=-90, le=90, description="위도", examples=[37.5665]),
                   r: int = Query(1000, gt=0, le=20000, description="반경(m)")):
    params = {"lon": lon, "lat": lat, "r": r, "limit": MAX_FEATURES}
    with connect() as conn:
        return conn.execute(LIBRARIES_NEAR, params).fetchone()[0]


STATS_BY_ADMDONG = """
SELECT json_build_object(
  'type', 'FeatureCollection',
  'features', coalesce(json_agg(json_build_object(
      'type', 'Feature',
      'geometry', ST_AsGeoJSON(geom, 6)::json,
      'properties', json_build_object('adm_cd', adm_cd, 'adm_nm', adm_nm, 'lib_count', lib_count)
  )), '[]'::json)
)
FROM (
  SELECT a.adm_cd, a.adm_nm,
         count(l.id) AS lib_count,                              -- 0개인 동도 0으로
         ST_SimplifyPreserveTopology(a.geom, 0.0005) AS geom    -- 약 50m 허용 오차로 가볍게
  FROM admdong a
  LEFT JOIN library l ON ST_Contains(a.geom, l.geom)            -- LEFT JOIN: 도서관 없는 동도 남김
  WHERE a.sidonm = %(sido)s
  GROUP BY a.ogc_fid
) t
"""


@app.get("/stats/by-admdong")
def stats_by_admdong(sido: str = Query(..., description="시도명", examples=["서울특별시"])):
    with connect() as conn:
        return conn.execute(STATS_BY_ADMDONG, {"sido": sido}).fetchone()[0]
