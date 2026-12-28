"""사이트마다 다른 표기를 한 가지로 맞춥니다."""
from __future__ import annotations

import re
from datetime import date, time

_COURSE_MAP = [
    (r"풀\s*코스|풀\s*마라톤|^풀$|full|^42(\.\d+)?k", "풀"),
    (r"하프|half|^21(\.\d+)?k", "하프"),
    (r"^(10)\s*(k|km)$", "10K"),
    (r"^(5)\s*(k|km)$", "5K"),
]


# 종목이 아니라 '아직 모름'을 뜻하는 값
_NOT_A_COURSE = re.compile(r"^(추후\s*(안내|공지|공개|발표)|미정|미공개|미공표|tbd|tba|-)$", re.I)


def course(c: str) -> str | None:
    s = c.strip().lower().replace(" ", "")
    if not s or _NOT_A_COURSE.match(c.strip()):
        return None
    for pat, name in _COURSE_MAP:
        if re.search(pat, s):
            return name
    m = re.fullmatch(r"(\d+(?:\.\d+)?)(k|km)", s)
    if m:
        return f"{m.group(1)}K"
    return c.strip()


def _split_outside_parens(text: str) -> list[str]:
    """쉼표·가운뎃점 등으로 나누되 괄호 안은 나누지 않습니다: '커플런(2인-남,여), 5K' → ['커플런(2인-남,여)', '5K']"""
    parts, buf, depth = [], [], 0
    for ch in text:
        if ch in "([（":
            depth += 1
        elif ch in ")]）" and depth:
            depth -= 1
        if depth == 0 and ch in ",·/|、":
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    parts.append("".join(buf))
    return parts


def courses(text: str | None) -> list[str]:
    if not text:
        return []
    out: list[str] = []
    for part in _split_outside_parens(text):
        c = course(part)
        if c and c not in out:
            out.append(c)
    return out


_DATE_RE = re.compile(r"(\d{4})\s*[.\-/년]\s*(\d{1,2})\s*[.\-/월]\s*(\d{1,2})")


def dates(text: str | None) -> list[date]:
    """'2026년 12월 1일 ~ 2027년 3월 21일', '2026.12.23' 같은 글에서 날짜를 순서대로 뽑습니다."""
    out = []
    for y, m, d in _DATE_RE.findall(text or ""):
        try:
            out.append(date(int(y), int(m), int(d)))
        except ValueError:
            pass
    return out


def start_time(text: str | None) -> time | None:
    m = re.search(r"(\d{1,2}):(\d{2})", text or "")
    if not m:
        return None
    h, mi = int(m.group(1)), int(m.group(2))
    return time(h, mi) if h < 24 and mi < 60 else None


def name_key(name: str) -> str:
    """같은 대회를 묶기 위한 이름: 연도, 회차, '대회', 괄호, 공백·기호를 뺍니다."""
    s = re.sub(r"\(.*?\)|\[.*?\]", "", name)
    s = re.sub(r"20\d{2}|제\s*\d+\s*회|\d+\s*회", "", s)
    s = re.sub(r"대회$|대회(?=\s)", "", s.strip())
    s = re.sub(r"[\s\W_]+", "", s)
    return s.lower()


def race_key(name: str, d: date | None) -> str:
    return f"{d.isoformat() if d else 'tbd'}|{name_key(name)}"


def host(url: str | None) -> str | None:
    """공식 사이트 비교용 도메인 (www. 제외). 블로그·SNS처럼 여러 대회가 같이 쓰는 곳은 None."""
    m = re.match(r"https?://([^/:?#]+)", url or "")
    if not m:
        return None
    h = m.group(1).lower().removeprefix("www.")
    shared = ("instagram.com", "naver.com", "daum.net", "kakao.com", "google.com", "forms.gle",
              "facebook.com", "youtube.com", "tistory.com", "creatorlink.net", "modoo.at")
    return None if any(h == s or h.endswith("." + s) for s in shared) else h


REGIONS = ["서울", "경기", "인천", "강원", "충북", "충남", "대전", "세종", "전북", "전남", "광주",
           "경북", "경남", "대구", "울산", "부산", "제주"]


def region(text: str | None) -> str | None:
    for r in REGIONS:
        if r in (text or ""):
            return r
    return None
