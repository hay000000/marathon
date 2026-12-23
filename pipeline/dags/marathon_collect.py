"""마라톤 대회 수집 DAG.

init_schema → (collect_runpick, collect_runningwikii) → merge_races → check_official_links → export_site_data

- export_site_data: 캘린더 화면이 읽는 저장소 루트의 races.js를 다시 만듭니다.

- 결과는 Airflow 연결 `marathon_db`(PostgreSQL)의 `marathon` 스키마에 저장합니다.
- marathon82.com은 약관이 자동 수집을 금지해서 수집하지 않습니다.
"""
from __future__ import annotations

import logging
from datetime import date, datetime, timezone

import pendulum
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.sdk import Param, dag, get_current_context, task

from marathon_pipeline import db, export
from marathon_pipeline.fetch import PoliteSession
from marathon_pipeline.sources import runningwikii, runpick

log = logging.getLogger(__name__)
CONN_ID = "marathon_db"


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
    def collect_runpick(params=None):
        s = PoliteSession(delay=float(params["delay"]))
        return _run(runpick.SOURCE, lambda st: runpick.collect(s, int(params["year"]), st))

    @task
    def collect_runningwikii(params=None):
        s = PoliteSession(delay=float(params["delay"]))
        since = date.fromisoformat(params["wikii_since"])
        return _run(runningwikii.SOURCE, lambda st: runningwikii.collect(s, int(params["year"]), since, st))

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

    @task(trigger_rule="all_done")  # 링크 확인이 실패해도 화면 데이터는 만듭니다
    def export_site_data(params=None):
        conn = _conn()
        try:
            n = export.write_site_js(conn, int(params["year"]), pendulum.now("Asia/Seoul"))
        finally:
            conn.close()
        log.info("%s 에 대회 %s개를 썼습니다", export.SITE_JS, n)
        return n

    init = init_schema()
    sources = [collect_runpick(), collect_runningwikii()]
    merged = merge_races()
    init >> sources >> merged >> check_official_links() >> export_site_data()


marathon_collect()
