-- 공간 인덱스 (함정 C 참고)
CREATE INDEX IF NOT EXISTS library_geom_idx ON library USING gist (geom);
CREATE INDEX IF NOT EXISTS library_geog_idx ON library USING gist ((geom::geography));
ANALYZE library;
