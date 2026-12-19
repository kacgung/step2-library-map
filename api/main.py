"""도서관 찾기 API

실행: uv run --env-file .env uvicorn api.main:app --reload
"""
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from api import queries
from api.db import fetch_geojson

MAX_FEATURES = 1000

app = FastAPI(title="우리 동네 공공도서관 찾기 API")

# web/index.html(다른 포트, 또는 file://)에서 부를 수 있게 허용
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"], allow_headers=["*"])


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


@app.get("/libraries")
def libraries(bbox: str = Query(..., description="minx,miny,maxx,maxy (EPSG:4326 경도·위도)",
                                examples=["126.9,37.5,127.1,37.6"])):
    params = parse_bbox(bbox) | {"limit": MAX_FEATURES}
    return fetch_geojson(queries.LIBRARIES_IN_BBOX, params)


@app.get("/libraries/near")
def libraries_near(lon: float = Query(..., ge=-180, le=180, description="경도", examples=[126.978]),
                   lat: float = Query(..., ge=-90, le=90, description="위도", examples=[37.5665]),
                   r: int = Query(1000, gt=0, le=20000, description="반경(m)")):
    params = {"lon": lon, "lat": lat, "r": r, "limit": MAX_FEATURES}
    return fetch_geojson(queries.LIBRARIES_NEAR, params)


@app.get("/stats/by-admdong")
def stats_by_admdong(sido: str = Query(..., description="시도명", examples=["서울특별시"])):
    return fetch_geojson(queries.STATS_BY_ADMDONG, {"sido": sido})
