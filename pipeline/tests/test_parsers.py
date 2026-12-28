import json
from datetime import date, time

from marathon_pipeline import normalize as N
from marathon_pipeline.sources import runningwikii, runpick


def test_courses():
    assert N.courses("풀코스·하프·10K·5K") == ["풀", "하프", "10K", "5K"]
    assert N.courses("하프, 10km, 5km") == ["하프", "10K", "5K"]
    assert N.courses("10km · 5.18km") == ["10K", "5.18K"]
    assert N.courses("풀마라톤, 하프마라톤") == ["풀", "하프"]
    # 괄호 안의 쉼표에서 자르지 않음, '추후 안내' 같은 값은 종목이 아님
    assert N.courses("11k-개인, 11k-커플런(2인-남,여)") == ["11k-개인", "11k-커플런(2인-남,여)"]
    assert N.courses("앱런(캐처카 추격, 거리 제한 없음), 5km") == ["앱런(캐처카 추격, 거리 제한 없음)", "5K"]
    assert N.courses("추후 안내") == [] and N.courses("미정") == []


def test_dates_and_key():
    assert N.dates("2026년 12월 1일 ~ 2027년 3월 21일") == [date(2026, 12, 1), date(2027, 3, 21)]
    assert N.race_key("2027 서울마라톤 (제97회 동아마라톤)", date(2027, 3, 21)) == \
        N.race_key("서울마라톤대회", date(2027, 3, 21))
    assert N.race_key("제12회 김대중 평화 마라톤", None) == "tbd|김대중평화마라톤"


RUNPICK_HTML = """<html><body>
<script type="application/ld+json">%s</script>
<main>접수 예정 2027 구미 박정희마라톤대회 2027.03.07 (일) 07:00 접수 2026.12.23 ~ 2027.02.10 마감</main>
<a href="/races/e51bbbb2-49c6-4dee-a9a6-83e30b9e7a11">x</a></body></html>""" % json.dumps({
    "@context": "https://schema.org", "@type": "SportsEvent", "name": "2027 구미 박정희마라톤대회",
    "startDate": "2027-03-07T07:00:00+09:00",
    "description": "경북 · 구미시민운동장 (경북 구미시) — 종목: 풀코스·하프·10K·5K",
    "location": {"name": "구미시민운동장", "address": {"addressRegion": "경북"}},
    "organizer": {"name": "구미시체육회", "url": "https://gumipchmarathon.kr/"},
    "offers": {"url": "https://gumipchmarathon.kr/", "validFrom": "2026-12-23"},
}, ensure_ascii=False)


def test_runpick():
    assert runpick.list_urls(RUNPICK_HTML) == ["https://run-pick.com/races/e51bbbb2-49c6-4dee-a9a6-83e30b9e7a11"]
    r = runpick.parse_detail(RUNPICK_HTML, "https://run-pick.com/races/e51bbbb2-49c6-4dee-a9a6-83e30b9e7a11")
    assert r["race_date"] == date(2027, 3, 7) and r["start_time"] == time(7, 0)
    assert r["courses"] == ["풀", "하프", "10K", "5K"]
    assert (r["reg_start"], r["reg_end"]) == (date(2026, 12, 23), date(2027, 2, 10))
    assert r["region"] == "경북" and r["official_url"] == "https://gumipchmarathon.kr/"


WIKII_HTML = """<article><table>
<tr><th>구분</th><th>내용</th></tr>
<tr><td>대회명</td><td>제12회 김대중 평화 마라톤</td></tr>
<tr><td>대회일시</td><td>2027년 3월 27일 (토) 출발 시간 08:00</td></tr>
<tr><td>종목</td><td>하프, 10km, 5km</td></tr>
<tr><td>지역</td><td>서울</td></tr>
<tr><td>장소</td><td>뚝섬한강공원 수변무대</td></tr>
<tr><td>접수기간</td><td>2026년 12월 1일 ~ 2027년 3월 21일</td></tr>
<tr><td>주최</td><td>김대중재단</td></tr>
<tr><td>홈페이지</td><td><a href="http://kdjrun.kr/">공식 홈페이지</a></td></tr>
</table></article>"""


def test_runningwikii():
    r = runningwikii.parse_post(WIKII_HTML, "https://runningwikii.com/entry/kim-dae-jung-peace-marathon-2027/")
    assert r["source_id"] == "kim-dae-jung-peace-marathon-2027"
    assert r["race_date"] == date(2027, 3, 27) and r["start_time"] == time(8, 0)
    assert r["courses"] == ["하프", "10K", "5K"] and r["region"] == "서울"
    assert (r["reg_start"], r["reg_end"]) == (date(2026, 12, 1), date(2027, 3, 21))
    assert r["official_url"] == "http://kdjrun.kr/"
    # 일정 모음 글은 대회 글이 아님
    assert runningwikii.parse_post("<table><tr><th>대회일</th><th>대회명</th></tr></table>", "u") is None


def test_sitemap_since():
    xml = ("<url><loc>https://a/1</loc><lastmod>2026-12-01T00:00:00+00:00</lastmod></url>"
           "<url><loc>https://a/2</loc><lastmod>2025-01-01T00:00:00+00:00</lastmod></url>")
    assert runningwikii.sitemap_urls(xml, date(2026, 9, 1)) == ["https://a/1"]


def test_group_races():
    from marathon_pipeline.db import group_races
    d = date(2027, 3, 21)
    row = lambda src, name, url=None, dd=d: {"source": src, "name": name, "race_date": dd, "official_url": url}
    g = group_races([
        row("runpick", "2027 서울마라톤 (제97회 동아마라톤)", "http://www.seoul-marathon.com/"),
        row("runningwikii", "2027 서울마라톤 겸 제97회 동아마라톤", "https://seoul-marathon.com/apply"),
        row("runpick", "전마협 무심천 노을 마라톤"),            # 같은 사이트·다른 대회는 따로
        row("runpick", "전마협 무심천 투데이 마라톤"),
        row("runningwikii", "희망드림 제24회 동계마라톤대회"),
        row("runpick", "희망드림 제24회 동계 국제마라톤대회"),  # 이름이 품지 않고 링크도 없으면 따로
        row("runningwikii", "정읍동학마라톤", dd=date(2027, 2, 28)),
        row("runpick", "2027 정읍동학마라톤", dd=date(2027, 2, 28)),
    ])
    sizes = sorted(len(v) for v in g.values())
    assert sizes == [1, 1, 1, 1, 2, 2]
