# 실습 데이터

| 파일 | 내용 | 인코딩 | 기준 |
|---|---|---|---|
| `libraries.csv` | 전국 도서관 3,627곳 (도서관명, 시도명, 시군구명, 도서관유형, 위도, 경도 등 28개 열) | CP949, 열 이름 한글 | 데이터기준일자 열 참고 (2026-12-19 내려받음) |
| `admdong.geojson` | 전국 행정동 경계 폴리곤 (adm_nm, adm_cd, adm_cd2, sido, sidonm, sgg, sggnm) | UTF-8, EPSG:4326 | 2026-10-01 판 |

- 위도·경도가 비어 있는 행이 있다. 적재할 때 걸러야 한다.
- 행정동 경계는 실습용으로 단순화된 자료라 실제 경계와 조금 다를 수 있다.

## 출처

- `libraries.csv`: 공공데이터포털 [전국도서관표준데이터](https://www.data.go.kr/data/15013109/standard.do) (각 지방자치단체·교육청 제공)
- `admdong.geojson`: 본 데이터는 통계청 통계지리정보서비스(SGIS, https://sgis.kostat.go.kr)에서 공공누리 제1유형으로 개방한 행정동 경계를 가공한 것이며(가공: vuski/admdongkor, https://github.com/vuski/admdongkor), CC BY 4.0으로 배포됩니다. 원본 파일: `ver20261001/HangJeongDong_ver20261001.geojson`
