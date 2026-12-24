"""marathon.race_calendar(dbt mart) → 캘린더 화면이 읽는 races.js 만들기.

화면이 기대하는 한 대회의 모양 (index.html 기준):
  id, name, date('YYYY-MM-DD'|null), month(date가 null일 때), country('KR'|그 밖), region('해외'면 해외),
  city, courses[], reg[시작, 마감](둘 다 있을 때만), time('HH:MM'), verified, src, major, note

합치기(손으로 정리한 대회 우선)는 merge_races, 정리·판단(종목, 지역, 링크)은 dbt가 끝낸 상태라
여기서는 모양만 바꿉니다. API도 같은 테이블을 읽어서 화면과 API의 대회 목록이 같습니다.
"""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SITE_JS = Path(os.environ.get("MARATHON_SITE_JS", REPO / "races.js"))

SQL = """
    select race_id, name, race_date, race_month, start_time, country, region, city, courses,
           reg_start, reg_end, verified, major, note, link_url
    from marathon.race_calendar
    order by race_date nulls last, race_month, name
"""


def fetch_rows(conn) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute(SQL)
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]


def to_entry(row: dict) -> dict:
    """race_calendar 한 행 → 화면이 읽는 대회 하나."""
    e = {
        "id": row["race_id"],
        "name": row["name"],
        "date": row["race_date"].isoformat() if row["race_date"] else None,
    }
    if not row["race_date"]:
        e["month"] = row["race_month"]
    if row["start_time"]:
        e["time"] = row["start_time"].strftime("%H:%M")
    e.update(country=row["country"], region=row["region"], city=row["city"] or "장소 확인 필요",
             courses=list(row["courses"] or []))
    if row["reg_start"] and row["reg_end"]:
        e["reg"] = [row["reg_start"].isoformat(), row["reg_end"].isoformat()]
    if row["major"]:
        e["major"] = True
    e["verified"] = bool(row["verified"])
    if row["note"]:
        e["note"] = row["note"]
    e["src"] = row["link_url"]
    return e


def render(entries: list[dict], generated: datetime) -> str:
    body = ",\n".join("  " + json.dumps(e, ensure_ascii=False) for e in entries)
    return (
        "// 자동 생성 파일입니다. 직접 고치지 마세요.\n"
        "// 만든 곳: Airflow DAG marathon_collect → dbt marathon.race_calendar → export_site_data\n"
        "// 손으로 넣을 대회는 pipeline/data/manual_races.json 에 적습니다.\n"
        f"// 생성: {generated.strftime('%Y-%m-%d %H:%M')} KST · 대회 {len(entries)}개\n"
        f"window.RACES = [\n{body}\n];\n"
    )


def write_site_js(conn, generated: datetime, path: Path = SITE_JS) -> int:
    entries = [to_entry(r) for r in fetch_rows(conn)]
    tmp = path.with_suffix(".js.tmp")
    tmp.write_text(render(entries, generated), encoding="utf-8", newline="\n")
    tmp.replace(path)
    return len(entries)
