-- PostGIS 확장 켜기 (컨테이너를 새로 만들었을 때 한 번)
CREATE EXTENSION IF NOT EXISTS postgis;
SELECT postgis_full_version();
