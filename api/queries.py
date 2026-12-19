"""API에서 쓰는 SQL. 값은 모두 %(이름)s 파라미터로 바인딩한다 (SQL 인젝션 방지)."""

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
