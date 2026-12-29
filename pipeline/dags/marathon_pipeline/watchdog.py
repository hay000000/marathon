"""Airflow 바깥에서 수집이 살아 있는지 확인합니다: python -m marathon_pipeline.watchdog

Airflow가 꺼지면 DAG 안의 검사도 같이 멈추므로, Windows 작업 스케줄러가 이 모듈을 부릅니다
(scripts/watchdog.ps1). 문제가 있으면 한 줄에 하나씩 출력하고 1로 끝납니다.
확인 자체를 못 한 것도 문제로 봅니다.
"""
from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, timezone

import requests

from .checks import SOURCES

MAX_AGE = timedelta(hours=30)  # 하루 한 번 수집 + 여유 6시간
COMPONENTS = ("metadatabase", "scheduler", "dag_processor")


def airflow_problems(health: dict) -> list[str]:
    out = []
    for name in COMPONENTS:
        status = (health.get(name) or {}).get("status")
        if status != "healthy":
            out.append(f"Airflow {name} 상태 이상: {status}")
    return out


def _age(at: datetime, now: datetime) -> str:
    return f"{(now - at).total_seconds() / 3600:.0f}시간 전"


def data_problems(last_ok: dict[str, datetime], notes: dict[str, str], built_at: datetime | None,
                  now: datetime) -> list[str]:
    """last_ok: 출처별 마지막 정상 수집, notes: 가장 최근 실행이 이상이었던 출처의 이유."""
    out = []
    for source in SOURCES:
        at = last_ok.get(source)
        if source in notes:
            out.append(f"{source} {notes[source]}")
        elif at is None:
            out.append(f"{source} 정상 수집 기록 없음")
        elif now - at > MAX_AGE:
            out.append(f"{source} 수집 멈춤: 마지막 정상 수집 {_age(at, now)}")
    if built_at is None:
        out.append("race_calendar 비어 있음")
    elif now - built_at > MAX_AGE:
        out.append(f"race_calendar 갱신 멈춤: 마지막 갱신 {_age(built_at, now)}")
    return out


def check_airflow(url: str) -> list[str]:
    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        return airflow_problems(r.json())
    except (requests.RequestException, ValueError) as e:
        return [f"Airflow 응답 없음 ({type(e).__name__})"]


def check_data(dsn: str) -> list[str]:
    import psycopg2

    try:
        conn = psycopg2.connect(dsn, connect_timeout=10)
        try:
            with conn.cursor() as cur:
                cur.execute("select source, max(finished_at) from marathon.collect_run "
                            "where check_status = 'ok' group by source")
                last_ok = dict(cur.fetchall())
                cur.execute("select distinct on (source) source, check_status, check_note "
                            "from marathon.collect_run order by source, id desc")
                notes = {s: note for s, status, note in cur.fetchall() if status == "alert"}
                cur.execute("select max(built_at) from marathon.race_calendar")
                built_at = cur.fetchone()[0]
        finally:
            conn.close()
    except psycopg2.Error as e:
        return [f"수집 DB 확인 실패 ({type(e).__name__})"]
    return data_problems(last_ok, notes, built_at, datetime.now(timezone.utc))


def main() -> int:
    port = os.environ.get("AIRFLOW__API__PORT", "8081")
    problems = check_airflow(f"http://localhost:{port}/api/v2/monitor/health")
    problems += check_data(os.environ["AIRFLOW_CONN_MARATHON_DB"])
    print("\n".join(problems) if problems else "정상")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
