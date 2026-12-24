from datetime import date, datetime, time

from marathon_pipeline import db, export
from marathon_pipeline.sources import manual


def row(**kw):
    """marathon.race_calendar 한 행 (dbt가 종목·지역·링크를 이미 정리한 값)"""
    base = dict(race_id="r-0123456789", name="2027 서울마라톤 (제97회 동아마라톤)",
                race_date=date(2027, 3, 21), race_month=3, start_time=time(8, 0), country="KR", region="서울",
                city="광화문광장", courses=["풀", "10K", "하프"], reg_start=date(2026, 12, 1), reg_end=None,
                verified=False, major=False, note=None, link_url="http://seoul-marathon.com/")
    base.update(kw)
    return base


def test_to_entry_shape():
    e = export.to_entry(row())
    assert e["id"] == "r-0123456789" and e["courses"] == ["풀", "10K", "하프"]
    assert e["country"] == "KR" and e["region"] == "서울" and e["time"] == "08:00"
    assert "reg" not in e and "month" not in e and "major" not in e  # 없는 값은 내보내지 않음
    assert e["src"] == "http://seoul-marathon.com/" and e["verified"] is False
    assert export.to_entry(row(reg_end=date(2027, 1, 31)))["reg"] == ["2026-12-01", "2027-01-31"]


def test_to_entry_tbd_and_overseas():
    e = export.to_entry(row(race_date=None, race_month=10, note="공식 발표 전", city=None))
    assert e["date"] is None and e["month"] == 10 and e["note"] == "공식 발표 전" and e["city"] == "장소 확인 필요"
    e = export.to_entry(row(country="JP", region="해외", major=True, verified=True))
    assert e["country"] == "JP" and e["region"] == "해외" and e["major"] and e["verified"]


def src(source, sid, name, d, **kw):
    r = dict(source=source, source_id=sid, source_url=f"https://{source}/{sid}", name=name, race_date=d,
             start_time=None, region=None, venue=None, courses=[], reg_start=None, reg_end=None,
             organizer=None, official_url=None, raw={})
    r.update(kw)
    return r


def test_manual_wins_and_absorbs_duplicates():
    m = manual.to_row({"id": "seoul", "name": "서울마라톤 (제97회 동아마라톤)", "date": "2027-03-21", "country": "KR",
                       "region": "서울", "city": "광화문광장", "courses": ["풀", "10K"], "verified": True,
                       "src": "https://web.runit.co.kr/races/general/1215"})
    d = date(2027, 3, 21)
    rows = [m,
            src("runpick", "a", "2027 서울마라톤 (제97회 동아마라톤)", d, start_time=time(8, 0), courses=["풀코스", "하프"]),
            src("runningwikii", "b", "2027 서울마라톤 겸 제97회 동아마라톤", d),
            src("runningwikii", "c", "서울마라톤 2027", d),          # 같은 사이트가 두 번 올린 글도 manual에 묶임
            src("runningwikii", "d", "다른 대회", date(2027, 1, 5))]
    groups = list(db.group_races(rows).items())
    assert len(groups) == 2
    seoul = next(db.merge_group(k, rs) for k, rs in groups if any(r["source"] == "manual" for r in rs))
    assert seoul["race_id"] == "seoul" and seoul["verified"] and seoul["country"] == "KR"
    assert seoul["courses"] == ["풀", "10K"]  # 손으로 확인한 종목 우선
    assert seoul["start_time"] == time(8, 0) and seoul["venue"] == "광화문광장"  # 빈 칸만 채움
    assert seoul["sources"][0] == "manual" and len(seoul["sources"]) == 4


def test_manual_does_not_absorb_other_race_on_same_host():
    d = date(2027, 2, 20)
    rows = [manual.to_row({"id": "nangman-runner", "name": "낭만러너마라톤", "date": "2027-02-20", "src": "x"}),
            src("runningwikii", "a", "2027 낭만러너마라톤", d, official_url="http://hope-young.kr"),
            src("runningwikii", "b", "2027 희망 청춘 런", d, official_url="http://hope-young.kr/")]
    assert len(db.group_races(rows)) == 2


def test_manual_tbd_and_placeholders():
    r = manual.to_row({"id": "chuncheon", "name": "춘천마라톤", "date": None, "month": 10, "country": "KR",
                       "region": "기타", "city": "장소 확인 필요", "courses": [], "verified": False, "src": "x"})
    assert r["race_date"] is None and r["region"] is None and r["venue"] is None
    g = db.merge_group("tbd|춘천마라톤", [r])
    assert g["race_month"] == 10 and g["race_id"] == "chuncheon"


def test_render_is_loadable_js():
    js = export.render([{"id": "a", "name": "x"}], datetime(2026, 12, 23, 9, 0))
    assert "window.RACES = [" in js and js.rstrip().endswith("];")
