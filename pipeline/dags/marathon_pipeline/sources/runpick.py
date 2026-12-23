"""런픽(run-pick.com): 연도별 목록 → 대회 상세의 JSON-LD(SportsEvent)를 읽습니다."""
from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Iterator

from bs4 import BeautifulSoup

from .. import normalize as N
from ..fetch import PoliteSession

SOURCE = "runpick"
BASE = "https://run-pick.com"


def list_urls(html: str) -> list[str]:
    ids = dict.fromkeys(re.findall(r'href="/races/([0-9a-f-]{36})"', html))
    return [f"{BASE}/races/{i}" for i in ids]


def _event(html: str) -> dict | None:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "")
        except json.JSONDecodeError:
            continue
        for d in data.get("@graph", [data]) if isinstance(data, dict) else data:
            if isinstance(d, dict) and d.get("@type") == "SportsEvent":
                return d
    return None


def _page_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style"]):
        t.decompose()
    return re.sub(r"\s+", " ", soup.get_text(" "))


def parse_detail(html: str, url: str) -> dict | None:
    ev = _event(html)
    if not ev or not ev.get("name"):
        return None
    start = ev.get("startDate") or ""
    race_date = start_time = None
    if start:
        dt = datetime.fromisoformat(start)
        race_date = dt.date()
        if "T" in start:
            start_time = dt.time().replace(tzinfo=None)
    loc = ev.get("location") or {}
    addr = loc.get("address") or {}
    desc = ev.get("description") or ""
    m = re.search(r"종목\s*[:：]\s*(.+)$", desc)
    org = ev.get("organizer") or {}
    offer = ev.get("offers") or {}

    # 접수 기간: 본문 '접수 2026.11.01 ~ 2027.01.31' 또는 '접수 2026.12.23 시작 (마감일 미공표)'
    text = _page_text(html)
    rm = re.search(r"접수\s+(\d{4}\.\d{1,2}\.\d{1,2})(?:\s*[~\-–]\s*(\d{4}\.\d{1,2}\.\d{1,2}))?", text)
    reg = N.dates(" ".join(g for g in (rm.groups() if rm else ()) if g))
    reg_start = reg[0] if reg else N.dates(offer.get("validFrom"))[0] if offer.get("validFrom") else None
    reg_end = reg[1] if len(reg) > 1 else None

    return {
        "source": SOURCE,
        "source_id": url.rstrip("/").rsplit("/", 1)[-1],
        "source_url": url,
        "name": ev["name"].strip(),
        "race_date": race_date,
        "start_time": start_time,
        "region": addr.get("addressRegion") or N.region(loc.get("name")),
        "venue": loc.get("name"),
        "courses": N.courses(m.group(1) if m else None),
        "reg_start": reg_start,
        "reg_end": reg_end,
        "organizer": org.get("name"),
        "official_url": offer.get("url") or org.get("url"),
        "raw": ev,
    }


def collect(session: PoliteSession, year: int, stats: dict) -> Iterator[dict]:
    r = session.get(f"{BASE}/races/year/{year}")
    stats["pages"] += 1
    for url in list_urls(r.text):
        try:
            d = session.get(url)
            stats["pages"] += 1
            race = parse_detail(d.text, url)
        except Exception:  # noqa: BLE001 — 한 대회가 실패해도 계속
            stats["failed"] += 1
            continue
        if race and race["race_date"] and race["race_date"].year == year:
            stats["parsed"] += 1
            yield race
        elif not race:
            stats["failed"] += 1
