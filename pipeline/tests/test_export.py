from datetime import date, datetime, time

from marathon_pipeline import export


def row(**kw):
    """marathon.race_calendar 한 행 (dbt가 종목·지역·링크를 이미 정리한 값)"""
    base = dict(race_id="r-0123456789", name="2027 서울마라톤 (제97회 동아마라톤)",
                race_date=date(2027, 3, 21), start_time=time(8, 0), country="KR", region="서울",
                city="광화문광장", courses=["풀", "10K", "하프"], reg_start=date(2026, 12, 1), reg_end=None,
                link_url="http://seoul-marathon.com/")
    base.update(kw)
    return base


def test_to_entry_shape():
    e = export.to_entry(row())
    assert e["id"] == "r-0123456789" and e["courses"] == ["풀", "10K", "하프"]
    assert e["country"] == "KR" and e["region"] == "서울" and e["time"] == "08:00"
    assert "reg" not in e  # 마감일이 없으면 접수 기간을 내보내지 않음
    assert e["src"] == "http://seoul-marathon.com/" and e["verified"] is False
    e = export.to_entry(row(reg_end=date(2027, 1, 31)))
    assert e["reg"] == ["2026-12-01", "2027-01-31"]


def test_overseas_without_city():
    e = export.to_entry(row(country="INT", region="해외", city=None))
    assert e["country"] == "INT" and e["region"] == "해외" and e["city"] == "장소 확인 필요"


def test_merge_keeps_manual():
    manual = [{"id": "seoul", "name": "서울마라톤 (제97회 동아마라톤)", "date": "2027-03-21", "country": "KR",
               "region": "서울", "city": "광화문광장 → 잠실종합운동장", "courses": ["풀", "10K"], "verified": True,
               "src": "https://web.runit.co.kr/races/general/1215"},
              {"id": "chuncheon", "name": "춘천마라톤", "date": None, "month": 10, "country": "KR", "region": "강원",
               "city": "춘천", "courses": [], "verified": False, "src": "x"}]
    collected = [export.to_entry(row()), export.to_entry(row(race_id="r-k2", name="다른 대회", race_date=date(2027, 1, 5)))]
    out = export.merge(manual, collected)
    assert [e["id"] for e in out][0] == collected[1]["id"]  # 날짜순
    seoul = next(e for e in out if e["id"] == "seoul")
    assert seoul["verified"] and seoul["src"].startswith("https://web.runit") and seoul["time"] == "08:00"
    assert out[-1]["id"] == "chuncheon" and len(out) == 3


def test_render_is_loadable_js():
    js = export.render([{"id": "a", "name": "x"}], datetime(2026, 12, 23, 9, 0))
    assert "window.RACES = [" in js and js.rstrip().endswith("];")
