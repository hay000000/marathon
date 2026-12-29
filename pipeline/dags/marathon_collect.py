"""마라톤 대회 수집 DAG.

init_schema → (load_manual, collect_runpick, collect_runningwikii) → merge_races → check_official_links → dbt_build → export_site_data

  └ 수집 셋이 끝나면 check_collection 이 따로 돕니다

- check_collection: 출처별 수집 건수를 평소와 비교합니다. 급감·실패가 있으면 이 태스크가 실패해 실행 전체가 실패로 남습니다.
  받은 데이터는 지우지 않고 쌓기만 하므로 화면 갱신은 막지 않습니다.
- load_manual: 손으로 확인한 대회(pipeline/data/manual_races.json)를 출처 manual 로 넣습니다. 합칠 때 가장 먼저 씁니다.
- dbt_build: pipeline/dbt 의 모델을 만들고 test합니다 (staging view → mart table marathon.race_calendar).
  test가 실패하면 export_site_data를 건너뛰어, 화면에는 마지막으로 test를 통과한 데이터가 남습니다.
- export_site_data: race_calendar를 그대로 읽어 캘린더 화면이 읽는 저장소 루트의 races.js를 다시 만듭니다.

- 결과는 Airflow 연결 `marathon_db`(PostgreSQL)의 `marathon` 스키마에 저장합니다.
- marathon82.com은 약관이 자동 수집을 금지해서 수집하지 않습니다.
"""
from __future__ import annotations

import json
import logging
import os
import shlex
from datetime import date, datetime, timezone
from pathlib import Path

import pendulum
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.sdk import Param, dag, get_current_context, task

from marathon_pipeline import checks, db, export
from marathon_pipeline.fetch import PoliteSession
from marathon_pipeline.sources import manual, runningwikii, runpick

log = logging.getLogger(__name__)
CONN_ID = "marathon_db"
DBT_DIR = Path(__file__).resolve().parents[1] / "dbt"
# dbt는 Airflow와 라이브러리가 겹치지 않게 따로 둔 conda 환경(marathon_dbt)에 있습니다 (scripts/env.sh)
DBT_BIN = os.environ.get("DBT_BIN", str(Path.home() / "miniconda3/envs/marathon_dbt/bin/dbt"))


def _conn():
    return PostgresHook(postgres_conn_id=CONN_ID).get_conn()


def _run(source: str, collect) -> dict:
    ctx = get_current_context()
    started = datetime.now(timezone.utc)
    stats = {"pages": 0, "parsed": 0, "failed": 0}
    races = list(collect(stats))
    conn = _conn()
    try:
        db.upsert_source_races(conn, races)
        db.record_run(conn, ctx["run_id"], source, stats, started)
    finally:
        conn.close()
    log.info("%s: %s", source, stats)
    return stats


@dag(
    dag_id="marathon_collect",
    schedule="0 6 * * *",
    start_date=pendulum.datetime(2026, 12, 1, tz="Asia/Seoul"),
    catchup=False,
    max_active_runs=1,
    tags=["marathon"],
    params={
        "year": Param(2027, type="integer", description="수집할 대회 연도"),
        "wikii_since": Param("2026-09-01", type="string", description="러닝위키: 이 날짜 이후 수정된 글만 봅니다"),
        "delay": Param(1.0, type="number", description="같은 사이트 요청 사이 쉬는 초"),
    },
    doc_md=__doc__,
)
def marathon_collect():
    @task
    def init_schema():
        conn = _conn()
        try:
            db.init_schema(conn)
        finally:
            conn.close()

    @task
    def load_manual():
        stats = _run(manual.SOURCE, manual.collect)
        conn = _conn()
        try:
            ids = [r["source_id"] for r in manual.collect({})]
            removed = db.remove_stale(conn, manual.SOURCE, ids)
        finally:
            conn.close()
        log.info("손으로 정리한 대회 %s개 (목록에서 빠져 지운 것 %s개)", stats["parsed"], removed)
        return stats

    @task
    def collect_runpick(params=None):
        s = PoliteSession(delay=float(params["delay"]))
        return _run(runpick.SOURCE, lambda st: runpick.collect(s, int(params["year"]), st))

    @task
    def collect_runningwikii(params=None):
        s = PoliteSession(delay=float(params["delay"]))
        since = date.fromisoformat(params["wikii_since"])
        return _run(runningwikii.SOURCE, lambda st: runningwikii.collect(s, int(params["year"]), since, st))

    @task(trigger_rule="all_done")  # 수집이 실패해도 돌고, 마지막 태스크라서 실패하면 실행 전체가 실패로 남습니다
    def check_collection():
        conn = _conn()
        try:
            problems = checks.check_run(conn, get_current_context()["run_id"])
        finally:
            conn.close()
        if problems:
            raise RuntimeError("수집 이상: " + ", ".join(f"{s} {why}" for s, why in problems.items()))

    @task(trigger_rule="all_done")  # 한 사이트가 실패해도 받은 만큼 합칩니다
    def merge_races():
        conn = _conn()
        try:
            n = db.merge_races(conn)
        finally:
            conn.close()
        log.info("합친 대회 %s개", n)
        return n

    @task
    def check_official_links():
        conn = _conn()
        try:
            urls = db.official_urls(conn)
        finally:
            conn.close()
        s = PoliteSession(delay=0.5, retries=1, timeout=15)
        out = []
        for u in urls:
            try:
                r = s.get(u, check_robots=False)  # 사람이 누를 링크가 열리는지만 한 번 봅니다
                out.append({"url": u, "ok": r.status_code < 400, "status_code": r.status_code, "final_url": r.url})
            except Exception as e:  # noqa: BLE001
                out.append({"url": u, "ok": False, "error": str(e)[:500]})
        conn = _conn()
        try:
            db.save_link_check(conn, out)
        finally:
            conn.close()
        bad = sum(not r["ok"] for r in out)
        log.info("링크 %s개 중 열리지 않음 %s개", len(out), bad)
        return {"checked": len(out), "broken": bad}

    @task.bash(trigger_rule="all_done")  # 링크 확인이 실패해도 마지막 확인 결과로 만듭니다
    def dbt_build(params=None):
        d = shlex.quote(str(DBT_DIR))
        dbt = f"{shlex.quote(DBT_BIN)} --no-use-colors"
        args = f"--project-dir {d} --profiles-dir {d}"
        year_vars = shlex.quote(json.dumps({"year": int(params["year"])}))
        return f"{dbt} source freshness {args} && {dbt} build {args} --vars {year_vars}"

    @task  # dbt test를 통과했을 때만 화면 데이터를 바꿉니다
    def export_site_data():
        conn = _conn()
        try:
            n = export.write_site_js(conn, pendulum.now("Asia/Seoul"))
        finally:
            conn.close()
        log.info("%s 에 대회 %s개를 썼습니다", export.SITE_JS, n)
        return n

    init = init_schema()
    sources = [load_manual(), collect_runpick(), collect_runningwikii()]
    merged = merge_races()
    init >> sources >> check_collection()
    sources >> merged >> check_official_links() >> dbt_build() >> export_site_data()


marathon_collect()
