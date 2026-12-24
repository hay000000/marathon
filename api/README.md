# 마라톤 캘린더 API (FastAPI)

dbt가 만든 `marathon.race_calendar` 를 읽기만 하는 API입니다. 화면(`web/`)과 `races.js`가 같은 테이블을 보므로 대회 목록이 같습니다.

```
Airflow 수집 → merge_races → dbt (stg_* → race_calendar) → ┬ races.js (지금 화면)
                                                            └ 이 API  (새 화면 web/)
```

- 스택: FastAPI · SQLAlchemy 2 · psycopg 3 · Pydantic 2 (conda 환경 `marathon_api`, Python 3.12)
- DB 접속은 `pipeline/scripts/env.sh` 와 같은 환경 변수(`MARATHON_PGHOST` 등). 비밀번호는 `~/.pgpass`.

## 실행 (WSL)

```bash
bash api/scripts/setup.sh   # 처음 한 번
bash api/scripts/start.sh   # http://localhost:8000/docs (Swagger, 바뀌면 자동 재시작)
source api/scripts/env.sh && cd api && pytest -q   # 테스트 (실제 DB에 붙음)
```

CORS 허용 주소는 `MARATHON_CORS_ORIGINS` (기본 `http://localhost:3000`, 쉼표로 여러 개).

## 엔드포인트

| 메서드·경로 | 내용 |
|---|---|
| `GET /api/races` | 대회 목록. 대회일 순 (미정은 맨 뒤) |
| `GET /api/races/{id}` | 대회 하나 (없으면 404) |
| `GET /api/stats/monthly` | 1~12월 국내·해외 대회 수 (월 막대용) |
| `GET /api/meta` | 전체·국내·해외·접수 중 수, 데이터 기준 시각(`built_at`), 지역 목록(많은 순) |
| `GET /health` | DB 연결 확인 |

`/api/races` 파라미터 (같은 이름을 여러 번 쓰면 그중 하나라도 맞으면):

| 이름 | 값 | 예 |
|---|---|---|
| `q` | 대회명·장소 검색 | `q=춘천` |
| `scope` | `domestic` / `overseas` | |
| `region` | 지역 (여러 개) | `region=서울&region=경기` |
| `course` | `full` / `half` / `10k` / `5k` (여러 개) | `course=full&course=half` |
| `month` | 1~12 (여러 개) | `month=3` |
| `status` | `upcoming` 접수 전 / `open` 접수 중 / `closed` 마감 / `unknown` (여러 개) | `status=open` |
| `verified`, `major` | `true` / `false` | `major=true` |
| `limit`, `offset` | 1~500 (기본 200), 0~ | |

잘못된 값은 422로 거절합니다.

## 응답의 대회 하나 (Race)

```json
{
  "id": "seoul",                       // '내 대회' 저장용. races.js 의 id와 같음
  "name": "서울마라톤 (제97회 동아마라톤)",
  "date": "2027-03-21",                // 미정이면 null (month만 있음)
  "month": 3,
  "start_time": "08:00",               // 없으면 null
  "country": "KR",                     // 해외: JP·US … 또는 INT(나라 미상)
  "is_domestic": true,
  "region": "서울",                    // 국내 지역 / 정보 없으면 "기타" / 해외는 "해외"
  "city": "광화문광장 → 잠실종합운동장", // 없으면 null
  "courses": ["풀", "10K"],            // 풀·하프·10K·5K, 그 밖은 원래 표기 (예: "32K")
  "registration": {"start": "2026-12-01", "end": null, "status": "open"},
  "verified": true,                    // 사람이 공식 사이트에서 날짜 확인 → '공식 확인' 표시
  "major": false,                      // 세계 메이저
  "note": null,                        // 예: "10월 하순 일요일 예상, 공식 발표 전"
  "link_url": "https://...",           // 사람이 누를 링크
  "official_url": "http://...",
  "official_url_ok": true,             // 공식 링크가 마지막 확인 때 열렸는지
  "sources": ["manual", "runpick", "runningwikii"]
}
```

- `registration.status`는 데이터를 만든 날(`/api/meta`의 `built_at`) 기준입니다. 화면에서 D-day를 셀 때는 `start`·`end`로 직접 계산하세요.
- `registration.start`만 있고 `end`가 없는 대회도 있습니다 (마감일 미공표). 이때 status는 `open`.
- 컬럼 설명 원본: `pipeline/dbt/models/marts/_marts.yml`
