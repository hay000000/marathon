"""PostgreSQL 저장. DB-API 연결(psycopg2/psycopg)을 받아 씁니다."""
from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, time
from pathlib import Path

from . import normalize as N

SCHEMA_SQL = Path(__file__).resolve().parents[2] / "sql" / "schema.sql"

COLS = ["source", "source_id", "source_url", "name", "race_date", "start_time", "region", "venue",
        "courses", "reg_start", "reg_end", "organizer", "official_url"]


def init_schema(conn) -> None:
    with conn.cursor() as cur:
        cur.execute(SCHEMA_SQL.read_text(encoding="utf-8"))
    conn.commit()


def _json_default(o):
    if isinstance(o, (date, datetime, time)):
        return o.isoformat()
    return str(o)


def upsert_source_races(conn, races: list[dict]) -> int:
    if not races:
        return 0
    sql = f"""
        insert into marathon.source_race ({", ".join(COLS)}, raw)
        values ({", ".join(["%s"] * len(COLS))}, %s::jsonb)
        on conflict (source, source_id) do update set
          {", ".join(f"{c} = excluded.{c}" for c in COLS[2:])},
          raw = excluded.raw, last_seen_at = now()
    """
    with conn.cursor() as cur:
        for r in races:
            cur.execute(sql, [r[c] for c in COLS] + [json.dumps(r["raw"], ensure_ascii=False, default=_json_default)])
    conn.commit()
    return len(races)


def record_run(conn, run_id: str, source: str, stats: dict, started_at: datetime) -> None:
    with conn.cursor() as cur:
        cur.execute(
            "insert into marathon.collect_run (run_id, source, pages, parsed, failed, started_at) values (%s,%s,%s,%s,%s,%s)",
            [run_id, source, stats["pages"], stats["parsed"], stats["failed"], started_at],
        )
    conn.commit()


# 같은 대회를 여러 사이트가 다룰 때 어느 값을 먼저 쓸지
PRIORITY = {"runpick": 0, "runningwikii": 1}
MERGE_FIELDS = ["name", "race_date", "start_time", "region", "venue", "reg_start", "reg_end", "organizer", "official_url"]


def group_races(rows: list[dict]) -> dict[str, list[dict]]:
    """같은 대회끼리 묶습니다.

    1) 날짜 + 정규화한 이름이 같으면 묶음
    2) 날짜가 같고 사이트가 다르며, 공식 사이트 도메인이 같거나 한 이름이 다른 이름을 품으면 묶음
       (같은 사이트 안의 두 행은 서로 다른 대회로 봅니다)
    """
    groups: dict[str, list[dict]] = {}
    for r in sorted(rows, key=lambda r: PRIORITY.get(r["source"], 9)):
        groups.setdefault(N.race_key(r["name"], r["race_date"]), []).append(r)

    keys = list(groups)
    for i, a in enumerate(keys):
        if a not in groups:
            continue
        for b in keys[i + 1:]:
            if b not in groups:
                continue
            ga, gb = groups[a], groups[b]
            if ga[0]["race_date"] is None or ga[0]["race_date"] != gb[0]["race_date"]:
                continue
            if {r["source"] for r in ga} & {r["source"] for r in gb}:
                continue
            ka, kb = a.split("|", 1)[1], b.split("|", 1)[1]
            hosts_a = {N.host(r["official_url"]) for r in ga} - {None}
            hosts_b = {N.host(r["official_url"]) for r in gb} - {None}
            if (hosts_a & hosts_b) or (min(len(ka), len(kb)) >= 4 and (ka in kb or kb in ka)):
                groups[a] = ga + gb
                del groups[b]
    return groups


def race_id(key: str) -> str:
    """화면 별표와 API가 쓰는 대회 id. race_key가 같으면 늘 같습니다."""
    return "r-" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:10]


def merge_races(conn) -> int:
    """source_race를 race_key로 묶어 marathon.race를 다시 만듭니다."""
    with conn.cursor() as cur:
        cur.execute(f"select {', '.join(COLS)} from marathon.source_race")
        rows = [dict(zip(COLS, r)) for r in cur.fetchall()]
    merged = []
    for key, rs in group_races(rows).items():
        rs.sort(key=lambda r: PRIORITY.get(r["source"], 9))
        m = {f: next((r[f] for r in rs if r[f]), None) for f in MERGE_FIELDS}
        m["courses"] = list(dict.fromkeys(c for r in rs for c in (r["courses"] or [])))
        m["sources"] = [r["source"] for r in rs]
        m["source_urls"] = [r["source_url"] for r in rs]
        m["race_key"] = key
        m["race_id"] = race_id(key)
        merged.append(m)

    cols = ["race_key", "race_id", *MERGE_FIELDS, "courses", "sources", "source_urls"]
    with conn.cursor() as cur:
        cur.execute("delete from marathon.race")
        for m in merged:
            cur.execute(
                f"insert into marathon.race ({', '.join(cols)}) values ({', '.join(['%s'] * len(cols))})",
                [m[c] for c in cols],
            )
    conn.commit()
    return len(merged)


def official_urls(conn) -> list[str]:
    with conn.cursor() as cur:
        cur.execute("select distinct official_url from marathon.race where official_url ~ '^https?://'")
        return [r[0] for r in cur.fetchall()]


def save_link_check(conn, results: list[dict]) -> None:
    with conn.cursor() as cur:
        for r in results:
            cur.execute(
                """insert into marathon.link_check (url, ok, status_code, final_url, error, checked_at)
                   values (%s,%s,%s,%s,%s,now())
                   on conflict (url) do update set ok=excluded.ok, status_code=excluded.status_code,
                     final_url=excluded.final_url, error=excluded.error, checked_at=now()""",
                [r["url"], r["ok"], r.get("status_code"), r.get("final_url"), r.get("error")],
            )
    conn.commit()
