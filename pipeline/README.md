# 마라톤 대회 수집 (Airflow)

국내 마라톤 일정 사이트에서 2027년 대회를 모아 Windows PostgreSQL(localhost:15432)의 `postgres` DB, `marathon` 스키마에 저장합니다.
Airflow 자체 기록은 WSL 안의 PostgreSQL(localhost:5432) `marathon_airflow` DB에 둡니다.
Airflow는 Windows에서 바로 돌지 않으므로 **WSL(Ubuntu)** 에서 실행합니다.

## 수집 대상

| 사이트 | 읽는 곳 | 비고 |
|---|---|---|
| 런픽 run-pick.com | `/races/year/2027` 목록 → 대회 상세의 JSON-LD(SportsEvent) | 공식 홈페이지 링크 포함 |
| 러닝위키 runningwikii.com | 사이트맵 → 대회 글의 `구분/내용` 표 | 홈페이지 칸의 링크 사용 |

- robots.txt를 지키고, 같은 사이트에는 1초 간격으로 요청합니다 (`delay` 파라미터).
- marathon82.com은 약관이 자동 수집을 금지해서 넣지 않았습니다.
- 일정 모음 사이트는 대회를 찾는 용도입니다. 사이트 내용을 통째로 다시 공개하지 말고 공식 사이트에서 확인한 값을 쓰세요.

## DAG `marathon_collect` (매일 06:00 KST)

```
init_schema → collect_runpick      ┐
            → collect_runningwikii ┴→ merge_races → check_official_links → export_site_data
```

`export_site_data`는 캘린더 화면이 읽는 저장소 루트의 `races.js`를 다시 만듭니다.

- `pipeline/data/manual_races.json`: 손으로 확인한 대회 (해외 메이저 등). 수집한 대회와 같은 대회면 이 값을 지키고 빈 칸만 채웁니다. id는 바꾸지 마세요 (화면의 '내 대회' 별표가 id로 저장됩니다).
- `verified`(공식 확인)는 손으로 확인한 대회만 true입니다.
- 접수 기간 `reg`는 시작일과 마감일이 둘 다 있을 때만 넣습니다.
- 지역을 못 찾은 대회는 해외(`country: INT`, `region: 해외`)로 봅니다.
- 다른 곳에 쓰려면 `MARATHON_SITE_JS` 환경 변수로 경로를 바꿉니다.

| 테이블 | 내용 |
|---|---|
| `marathon.source_race` | 사이트별 원본 한 행씩 (`raw` jsonb에 파싱 전 값) |
| `marathon.race` | 날짜 + 정규화한 이름으로 합친 대회. 값이 겹치면 런픽 우선 |
| `marathon.link_check` | 공식 링크가 실제로 열리는지 |
| `marathon.collect_run` | 실행마다 받은 페이지·대회·실패 수 |

## 실행 (WSL 터미널)

먼저 Windows PostgreSQL 비밀번호를 `~/.pgpass`에 적어 둡니다 (한 줄: `*:15432:*:postgres:비밀번호`, `chmod 600 ~/.pgpass`).

```bash
cd <저장소 경로>/pipeline   # WSL에서 본 경로, 예: /mnt/c/.../marathon/pipeline
bash scripts/setup.sh     # 처음 한 번: conda env marathon_airflow, DB marathon_airflow, marathon 스키마
bash scripts/start.sh     # Airflow 띄우기 → http://localhost:8081
```

- 로그인 비밀번호는 `~/marathon_airflow/simple_auth_manager_passwords.json.generated` 에 있습니다.
- 화면 없이 한 번만 돌리기: `source scripts/env.sh && airflow dags test marathon_collect`
- 테스트: `source scripts/env.sh && PYTHONPATH=dags pytest -q tests`

설정(DB 이름, 포트 등)은 `scripts/env.sh` 에 있고, 불러오기 전에 export 해서 바꿀 수 있습니다.

## 데이터 보기

```sql
-- 공식 링크가 열리는 2027년 대회
select r.race_date, r.name, r.region, r.courses, r.reg_start, r.reg_end, r.official_url
from marathon.race r join marathon.link_check l on l.url = r.official_url and l.ok
where r.race_date >= current_date
order by r.race_date;
```
