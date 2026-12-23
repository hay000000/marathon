"""러닝위키(runningwikii.com): 사이트맵 → 대회 글의 '구분/내용' 표를 읽습니다.

일정 모음 글(표 머리가 '대회일/대회명')은 대회 글이 아니라서 건너뜁니다.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Iterator

from bs4 import BeautifulSoup

from .. import normalize as N
from ..fetch import PoliteSession

SOURCE = "runningwikii"
BASE = "https://runningwikii.com"
SITEMAPS = ["post-sitemap.xml", "post-sitemap2.xml"]


def sitemap_urls(xml: str, since: date) -> list[str]:
    out = []
    for block in re.findall(r"<url>(.*?)</url>", xml, re.S):
        loc = re.search(r"<loc>([^<]+)</loc>", block)
        mod = re.search(r"<lastmod>(\d{4}-\d{2}-\d{2})", block)
        if loc and (not mod or date.fromisoformat(mod.group(1)) >= since):
            out.append(loc.group(1).strip())
    return out


def _info_table(soup: BeautifulSoup) -> tuple[dict[str, str], str | None] | None:
    for table in soup.find_all("table"):
        rows = {}
        home = None
        for tr in table.find_all("tr"):
            cells = tr.find_all(["th", "td"])
            if len(cells) < 2:
                continue
            k = cells[0].get_text(" ", strip=True)
            rows[k] = cells[1].get_text(" ", strip=True)
            if k == "홈페이지":
                a = cells[1].find("a", href=True)
                home = a["href"] if a else None
        if "대회명" in rows:
            return rows, home
    return None


def parse_post(html: str, url: str) -> dict | None:
    soup = BeautifulSoup(html, "html.parser")
    found = _info_table(soup)
    if not found:
        return None
    t, home = found
    when = t.get("대회일시") or t.get("대회일") or ""
    d = N.dates(when)
    reg = N.dates(t.get("접수기간"))
    venue = t.get("장소")
    return {
        "source": SOURCE,
        "source_id": url.rstrip("/").rsplit("/", 1)[-1],
        "source_url": url,
        "name": t["대회명"],
        "race_date": d[0] if d else None,
        "start_time": N.start_time(when),
        "region": N.region(t.get("지역")) or t.get("지역") or N.region(venue),
        "venue": venue,
        "courses": N.courses(t.get("종목")),
        "reg_start": reg[0] if reg else None,
        "reg_end": reg[1] if len(reg) > 1 else None,
        "organizer": t.get("주최"),
        "official_url": home,
        "raw": t,
    }


def collect(session: PoliteSession, year: int, since: date, stats: dict) -> Iterator[dict]:
    urls: list[str] = []
    for sm in SITEMAPS:
        r = session.get(f"{BASE}/{sm}")
        stats["pages"] += 1
        urls += sitemap_urls(r.text, since)
    for url in dict.fromkeys(urls):
        try:
            p = session.get(url)
            stats["pages"] += 1
            race = parse_post(p.text, url)
        except Exception:  # noqa: BLE001
            stats["failed"] += 1
            continue
        if race and race["race_date"] and race["race_date"].year == year:
            stats["parsed"] += 1
            yield race
