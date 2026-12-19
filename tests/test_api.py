"""API 테스트. PostGIS 컨테이너가 켜져 있고 데이터가 적재되어 있어야 한다.

실행: uv run --env-file .env pytest -q
"""
import pytest
from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)

SEOUL_BBOX = "126.9,37.5,127.1,37.6"
CITY_HALL = {"lon": 126.978, "lat": 37.5665}


def assert_feature_collection(body: dict) -> list:
    assert body["type"] == "FeatureCollection"
    assert isinstance(body["features"], list)
    for f in body["features"]:
        assert f["type"] == "Feature"
        assert f["geometry"]["type"] in ("Point", "MultiPolygon", "Polygon")
    return body["features"]


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_libraries_bbox_is_feature_collection():
    res = client.get("/libraries", params={"bbox": SEOUL_BBOX})
    assert res.status_code == 200
    features = assert_feature_collection(res.json())
    assert len(features) > 0
    for f in features:
        lon, lat = f["geometry"]["coordinates"]   # [경도, 위도]
        assert 126.9 <= lon <= 127.1 and 37.5 <= lat <= 37.6
        assert {"id", "name", "lib_type"} <= f["properties"].keys()


def test_libraries_limit():
    res = client.get("/libraries", params={"bbox": "124,33,132,39"})   # 전국
    assert len(res.json()["features"]) <= 1000


@pytest.mark.parametrize("bbox", ["abc", "1,2,3", "127.1,37.5,126.9,37.6", "200,37,201,38"])
def test_libraries_bad_bbox_is_422(bbox):
    res = client.get("/libraries", params={"bbox": bbox})
    assert res.status_code == 422


@pytest.mark.parametrize("r", [1000, 2000, 5000])
def test_near_sorted_and_within_radius(r):
    res = client.get("/libraries/near", params=CITY_HALL | {"r": r})
    assert res.status_code == 200
    distances = [f["properties"]["distance_m"] for f in assert_feature_collection(res.json())]
    assert distances == sorted(distances)
    assert all(d <= r for d in distances)


def test_near_finds_something_within_2km():
    res = client.get("/libraries/near", params=CITY_HALL | {"r": 2000})
    assert len(res.json()["features"]) > 0   # 축 순서를 뒤집으면 0건이 된다 (함정 B)


def test_near_bad_params_is_422():
    assert client.get("/libraries/near", params={"lon": "x", "lat": 37}).status_code == 422
    assert client.get("/libraries/near", params=CITY_HALL | {"r": -1}).status_code == 422


def test_stats_includes_empty_dongs():
    res = client.get("/stats/by-admdong", params={"sido": "서울특별시"})
    assert res.status_code == 200
    features = assert_feature_collection(res.json())
    counts = [f["properties"]["lib_count"] for f in features]
    assert len(features) == 427          # data/admdong.geojson(2026-10-01 판)의 서울 행정동 수
    assert 0 in counts                    # 도서관 0개인 동도 빠지지 않았다 (INNER JOIN 함정)
