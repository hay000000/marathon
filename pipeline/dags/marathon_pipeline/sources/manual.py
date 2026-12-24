"""손으로 확인한 대회 (pipeline/data/manual_races.json)를 수집 출처 하나(manual)로 넣습니다.

합칠 때 가장 먼저 씁니다: 같은 대회면 이 값이 이기고, 빈 칸만 다른 사이트 값으로 채웁니다.
id는 화면의 '내 대회' 별표가 쓰므로 바꾸지 마세요.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from .. import normalize as N

SOURCE = "manual"
MANUAL_JSON = Path(__file__).resolve().parents[3] / "data" / "manual_races.json"
PLACEHOLDER_CITY = {"", "장소 확인 필요"}


def to_row(e: dict) -> dict:
    reg = e.get("reg") or [None, None]
    return {
        "source": SOURCE,
        "source_id": e["id"],
        "source_url": e["src"],
        "name": e["name"],
        "race_date": date.fromisoformat(e["date"]) if e.get("date") else None,
        "start_time": N.start_time(e.get("time")),
        # '기타'·자리표시 값은 비워서 다른 사이트 값으로 채워지게 합니다
        "region": None if e.get("region") in (None, "기타", "해외") else e["region"],
        "venue": None if e.get("city", "") in PLACEHOLDER_CITY else e["city"],
        "courses": list(e.get("courses") or []),
        "reg_start": date.fromisoformat(reg[0]) if reg[0] else None,
        "reg_end": date.fromisoformat(reg[1]) if reg[1] else None,
        "organizer": None,
        "official_url": None,
        "raw": e,  # country, month, verified, major, note 는 merge_races가 여기서 읽습니다
    }


def collect(stats: dict, path: Path = MANUAL_JSON) -> list[dict]:
    rows = [to_row(e) for e in json.loads(path.read_text(encoding="utf-8"))]
    stats.update(pages=1, parsed=len(rows), failed=0)
    return rows
