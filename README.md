# 우리 동네 공공도서관 찾기 (STEP2 바이브 코딩 실습)

공간정보 서비스 개발 STEP2(바이브 코딩) 과정의 실습 저장소입니다. 이틀 동안 AI 코딩 도구와 함께 아래 서비스를 만듭니다.

```
[브라우저: Leaflet 지도] ──HTTP──▶ [FastAPI] ──SQL──▶ [PostGIS]
   지도 표시·클릭·검색              GeoJSON API          도서관 점 + 행정동 경계
```

## 준비물

- WSL2, Podman, uv, git, QGIS(함께 설치되는 `ogr2ogr` 사용), AI 코딩 도구(예: Google Antigravity)

## 시작하기

```bash
git clone https://github.com/kacgung/step2-library-map.git
cd step2-library-map
git checkout step-0
uv sync
copy .env.example .env      # PowerShell·cmd (Git Bash는 cp)
```

PostGIS 컨테이너:

```bash
podman machine init        # 처음 한 번만
podman machine start
podman run --name step2-db -e POSTGRES_PASSWORD=postgres -p 5432:5432 -d docker.io/postgis/postgis:16-3.4
podman exec -it step2-db psql -U postgres -c "CREATE EXTENSION IF NOT EXISTS postgis;"
```

## 자주 쓰는 명령

```bash
podman machine start                                   # PC를 켠 뒤 Podman 시작
podman start step2-db                                  # DB 다시 켜기
uv run --env-file .env python db/load_libraries.py     # 도서관 적재 (step-1부터)
uv run --env-file .env uvicorn api.main:app --reload   # API 실행 (step-2부터) → http://localhost:8000/docs
uv run python -m http.server 5500 -d web --bind 127.0.0.1   # 웹 페이지 → http://localhost:5500 (내 PC에서만)
uv run --env-file .env pytest -q                       # 테스트 (step-4)
```

`--env-file .env`는 `.env`의 `DATABASE_URL`을 환경변수로 넘겨 줍니다. 비밀번호를 코드에 쓰지 않기 위해서입니다.

행정동 경계는 QGIS와 함께 설치된 **OSGeo4W Shell**에서 넣습니다.

```bat
ogr2ogr -f PostgreSQL "PG:host=localhost user=postgres password=postgres dbname=postgres" data/admdong.geojson -nln admdong -nlt MULTIPOLYGON -lco GEOMETRY_NAME=geom -t_srs EPSG:4326
```

## 폴더

```
data/    실습 데이터 (도서관 CSV, 행정동 경계 GeoJSON) — 출처는 data/README.md
db/      DB 초기화 SQL, 적재 스크립트
api/     FastAPI
web/     Leaflet (index.html 한 장)
tests/   pytest
```

## 브랜치

막히면 해당 단계의 정답 브랜치로 옮겨 이어서 하면 됩니다. 옮기기 전에 지금 작업은 커밋하거나 `git stash`로 치워 두세요.

| 브랜치 | 상태 |
|---|---|
| `step-0` | 시작 상태 (데이터, 빈 폴더) |
| `step-1` | 데이터 적재 + 실습 1 완료: Leaflet 지도와 마커 |
| `step-2` | 실습 2 완료: /libraries API와 지도 연결 |
| `step-3` | 실습 3 완료: 반경 검색, 행정동 집계 |
| `step-4` | 테스트·리팩터링 완료 |
| `broken-1` | 디버깅 실습용으로 일부러 망가뜨린 상태 |

## 라이선스

- 코드: MIT (`LICENSE`)
- 데이터: 각 출처의 이용 조건을 따릅니다 (`data/README.md`)
