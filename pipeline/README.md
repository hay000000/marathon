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
init_schema → load_manual          ┐
            → collect_runpick      ┤
            → collect_runningwikii ┴→ merge_races → check_official_links → dbt_build → export_site_data
                                   └→ check_collection
```

- `dbt_build`: `pipeline/dbt` 의 모델을 만들고 test합니다. test가 하나라도 실패하면 `export_site_data`를 건너뛰어, 화면에는 마지막으로 통과한 데이터가 남습니다.
- `export_site_data`: dbt가 만든 `marathon.race_calendar`를 읽어 캘린더 화면이 읽는 저장소 루트의 `races.js`를 다시 만듭니다.

- `check_collection`: 출처별 수집 건수를 평소와 비교합니다 (아래 '수집 감시').

## 수집 감시

크롤러는 사이트가 막히거나 HTML이 바뀌어도 오류 없이 0건으로 끝날 수 있고, Airflow가 꺼지면 DAG 안의 검사도 함께 멈춥니다. 그래서 두 겹으로 봅니다.

| 어디서 | 무엇을 | 이상이면 |
|---|---|---|
| DAG 안 `check_collection` | 0건, 최근 정상 실행 5번의 중앙값보다 20% 넘게 감소, 실패한 페이지 10% 초과, 수집 기록 없음 | 실행 전체가 실패로 남고 `collect_run.check_status = 'alert'` |
| Airflow 바깥 `scripts/watchdog.ps1` | Airflow 응답·scheduler 상태, 출처별 마지막 정상 수집과 `race_calendar` 갱신이 30시간 이내인지, 최근 실행의 alert | Windows 알림 + `%LOCALAPPDATA%\marathon\watchdog.log` |

- 수집 이상은 화면 갱신을 막지 않습니다. 원본은 지우지 않고 쌓기만 해서, 덜 받아도 기존 대회가 사라지지 않습니다.
- 이상으로 판단한 실행은 비교 기준에서 뺍니다. 넣으면 며칠 뒤 나쁜 값이 '평소'가 되어 경고가 저절로 꺼집니다.
- 정말로 대회 수가 줄었거나 수집 연도를 바꿨으면 이전 기록을 기준에서 뺍니다: `update marathon.collect_run set check_status = 'ignored' where source = 'runpick' and id < <새 기준이 될 실행 id>;`
- 한계: PC가 꺼져 있는 동안에는 알리지 못하고, 켜진 뒤에 알립니다.

```powershell
# Windows PowerShell, pipeline 폴더에서
powershell -ExecutionPolicy Bypass -File scripts\watchdog.ps1            # 한 번 확인
powershell -ExecutionPolicy Bypass -File scripts\watchdog.ps1 -Install   # 매일 09:30 자동 확인 (해제: -Uninstall)
```

## dbt (`pipeline/dbt`)

수집(Airflow)과 변환(dbt)을 나눴습니다. dbt는 conda 환경 `marathon_dbt` 에 따로 설치합니다 (dbt-core 1.12, dbt-postgres 1.11).

```
source  marathon.source_race, race, link_check      (Airflow가 저장)
  ↓ staging (view)  stg_race, stg_link_check        종목 표기 통일, 빈 값 정리, 앞뒤 바뀐 접수 기간 비우기
  ↓ marts   (table) race_calendar                   화면·API용: 국내/해외·지역 판단, 접수 상태, 누를 링크, 종목 필터 컬럼
```

| test | 내용 |
|---|---|
| unique / not_null | race_id, race_key, 대회명, 대회일, 링크 주소 |
| accepted_values | country(KR/INT), region(국내 17개 지역·기타·해외), race_month, reg_status |
| assert_reg_period_valid | 접수 마감일 < 시작일인 행이 없어야 함 |
| assert_courses_normalized | 풀코스·10km 같은 원래 표기가 남지 않아야 함 |
| assert_source_race_unique | 원본 (사이트, id) 중복 없음 |
| assert_source_reg_period, assert_reg_before_race | 원본 오타 경고 (warn) |
| source freshness | 크롤링한 원본(manual 제외)이 2일 넘게 갱신 안 되면 경고, 7일이면 실패 |

```bash
source scripts/env.sh && cd dbt
$DBT_BIN build            # 모델 만들기 + test
$DBT_BIN docs generate && $DBT_BIN docs serve --port 8082   # 테이블 설명·흐름 그래프
```

- `pipeline/data/manual_races.json`: 손으로 확인한 대회 (해외 메이저 등). `load_manual`이 출처 `manual`로 넣고, `merge_races`가 가장 먼저 씁니다: 같은 대회면 이 값을 지키고 빈 칸만 채웁니다. id는 바꾸지 마세요 (화면의 '내 대회' 별표가 id로 저장됩니다).
- 화면(`races.js`)과 API(`api/`)는 같은 `marathon.race_calendar`를 읽어 대회 목록이 같습니다.
- `verified`(공식 확인)는 손으로 확인한 대회만 true입니다.
- 접수 기간 `reg`는 시작일과 마감일이 둘 다 있을 때만 넣습니다.
- 지역을 못 찾은 대회는 해외(`country: INT`, `region: 해외`)로 봅니다.
- 다른 곳에 쓰려면 `MARATHON_SITE_JS` 환경 변수로 경로를 바꿉니다.

| 테이블 | 내용 |
|---|---|
| `marathon.source_race` | 사이트별 원본 한 행씩 (`raw` jsonb에 파싱 전 값) |
| `marathon.race` | 날짜 + 정규화한 이름으로 합친 대회. 값이 겹치면 런픽 우선 |
| `marathon.link_check` | 공식 링크가 실제로 열리는지 |
| `marathon.collect_run` | 실행마다 받은 페이지·대회·실패 수와 평소 대비 판단 |
| `marathon.stg_race`, `stg_link_check` (view) | dbt staging |
| `marathon.race_calendar` (table) | dbt mart: 화면·API가 읽는 대회 목록 |

## 실행 (WSL 터미널)

먼저 Windows PostgreSQL 비밀번호를 `~/.pgpass`에 적어 둡니다 (한 줄: `*:15432:*:postgres:비밀번호`, `chmod 600 ~/.pgpass`).

```bash
cd <저장소 경로>/pipeline   # WSL에서 본 경로, 예: /mnt/c/.../marathon/pipeline
bash scripts/setup.sh     # 처음 한 번: conda env marathon_airflow·marathon_dbt, DB marathon_airflow, marathon 스키마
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
