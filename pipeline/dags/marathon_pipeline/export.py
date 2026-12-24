"""marathon.race_calendar(dbt mart) → 캘린더 화면이 읽는 races.js 만들기.

화면이 기대하는 한 대회의 모양 (index.html 기준):
  id, name, date('YYYY-MM-DD'|null), month(date가 null일 때), country('KR'|그 밖), region('해외'면 해외),
  city, courses[], reg[시작, 마감](둘 다 있을 때만), time('HH:MM'), verified, src, major, note

- 손으로 정리한 대회(pipeline/data/manual_races.json)를 먼저 두고, 수집한 대회와 같은 대회면 빈 칸만 채웁니다.
  손으로 정리한 대회의 id는 그대로 둡니다 (화면의 '내 대회' 별표가 id로 저장되기 때문).
- 수집한 대회의 id(race_id)는 merge_races가 race_key에서 만들어 매번 같습니다.
- verified(공식 확인)는 사람이 공식 사이트에서 확인한 대회에만 true. 수집한 대회는 false.
"""
from __future__ import annotations

import json
import os
from datetime import date, datetime
from pathlib import Path

from . import normalize as N

REPO = Path(__file__).resolve().parents[3]
MANUAL_JSON = REPO / "pipeline" / "data" / "manual_races.json"
SITE_JS = Path(os.environ.get("MARATHON_SITE_JS", REPO / "races.js"))

PLACEHOLDER_CITY = {"", "장소 확인 필요"}


def fetch_rows(conn, year: int) -> list[dict]:
    """dbt가 만든 marathon.race_calendar 를 읽습니다 (종목 통일, 지역·해외 판단, 링크 선택은 dbt에서)."""
    sql = """
        select race_id, name, race_date, start_time, country, region, city, courses,
               reg_start, reg_end, link_url
        from marathon.race_calendar
        where extract(year from race_date) = %s
        order by race_date, name
    """
    with conn.cursor() as cur:
        cur.execute(sql, [year])
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]


def to_entry(row: dict) -> dict:
    """race_calendar 한 행 → 화면이 읽는 대회 하나."""
    e = {
        "id": row["race_id"],
        "name": row["name"],
        "date": row["race_date"].isoformat() if row["race_date"] else None,
        "country": row["country"],
        "region": row["region"],
        "city": row["city"] or "장소 확인 필요",
        "courses": list(row["courses"] or []),
        "verified": False,
        "src": row["link_url"],
    }
    if row["start_time"]:
        e["time"] = row["start_time"].strftime("%H:%M")
    if row["reg_start"] and row["reg_end"]:
        e["reg"] = [row["reg_start"].isoformat(), row["reg_end"].isoformat()]
    return e


def _same(a: dict, b: dict) -> bool:
    if not a.get("date") or a.get("date") != b.get("date"):
        return False
    ka, kb = N.name_key(a["name"]), N.name_key(b["name"])
    return ka == kb or (min(len(ka), len(kb)) >= 4 and (ka in kb or kb in ka))


def merge(manual: list[dict], collected: list[dict]) -> list[dict]:
    out = [dict(m) for m in manual]
    for c in collected:
        m = next((m for m in out if _same(m, c)), None)
        if m is None:
            out.append(c)
            continue
        # 손으로 정리한 값을 지키고 빈 칸만 채움
        if not m.get("courses"):
            m["courses"] = c["courses"]
        if m.get("city", "") in PLACEHOLDER_CITY:
            m["city"] = c["city"]
        if m.get("region") in (None, "기타") and c["region"] != "해외":
            m["region"] = c["region"]
        for k in ("reg", "time"):
            if k not in m and k in c:
                m[k] = c[k]
        if not m.get("verified"):
            m["src"] = c["src"] or m.get("src")
    out.sort(key=lambda e: (e.get("date") or f"2027-{e.get('month', 12):02d}-99", e["name"]))
    return out


def render(entries: list[dict], generated: datetime) -> str:
    body = ",\n".join("  " + json.dumps(e, ensure_ascii=False) for e in entries)
    return (
        "// 자동 생성 파일입니다. 직접 고치지 마세요.\n"
        "// 만든 곳: Airflow DAG marathon_collect → export_site_data (pipeline/dags/marathon_pipeline/export.py)\n"
        "// 손으로 넣을 대회는 pipeline/data/manual_races.json 에 적습니다.\n"
        f"// 생성: {generated.strftime('%Y-%m-%d %H:%M')} KST · 대회 {len(entries)}개\n"
        f"window.RACES = [\n{body}\n];\n"
    )


def write_site_js(conn, year: int, generated: datetime, path: Path = SITE_JS) -> int:
    manual = json.loads(MANUAL_JSON.read_text(encoding="utf-8"))
    entries = merge(manual, [to_entry(r) for r in fetch_rows(conn, year)])
    tmp = path.with_suffix(".js.tmp")
    tmp.write_text(render(entries, generated), encoding="utf-8", newline="\n")
    tmp.replace(path)
    return len(entries)
