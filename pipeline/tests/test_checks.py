from datetime import datetime, timedelta, timezone

from marathon_pipeline import watchdog
from marathon_pipeline.checks import SOURCES, judge

NOW = datetime(2026, 12, 30, 0, 0, tzinfo=timezone.utc)
HEALTHY = {c: {"status": "healthy"} for c in watchdog.COMPONENTS}


def run(parsed, pages=112, failed=0):
    return {"parsed": parsed, "pages": pages, "failed": failed}


def test_normal_growth_is_ok():
    assert judge(run(111), [105, 99]) is None
    assert judge(run(111), []) is None  # 비교할 기록이 없으면 통과


def test_silent_failures_are_caught():
    assert "0개" in judge(run(0, pages=1), [])  # 목록 페이지가 막혀도 태스크는 성공으로 끝남
    assert "기록 없음" in judge(None, [105])
    assert "급감" in judge(run(80), [111, 105, 99])
    assert "실패 과다" in judge(run(95, failed=16), [105])


def test_drop_boundary():
    assert judge(run(80), [100]) is None
    assert judge(run(79), [100]) is not None


def test_watchdog_quiet_when_fresh():
    ok = {s: NOW - timedelta(hours=3) for s in SOURCES}
    assert watchdog.data_problems(ok, {}, NOW - timedelta(hours=3), NOW) == []
    assert watchdog.airflow_problems(HEALTHY) == []


def test_watchdog_sees_one_dead_source_behind_fresh_manual():
    ok = {s: NOW - timedelta(hours=3) for s in SOURCES} | {"runpick": NOW - timedelta(days=5)}
    out = watchdog.data_problems(ok, {}, NOW, NOW)
    assert len(out) == 1 and "runpick" in out[0] and "120시간" in out[0]


def test_watchdog_reports_alert_missing_and_stale_mart():
    ok = {"manual": NOW, "runpick": NOW}
    out = watchdog.data_problems(ok, {"runpick": "급감: 평소 105개 → 3개"}, NOW - timedelta(days=2), NOW)
    assert len(out) == 3
    assert "급감" in out[0] and "runningwikii" in out[1] and "race_calendar" in out[2]


def test_watchdog_airflow_down():
    assert watchdog.airflow_problems({**HEALTHY, "scheduler": {"status": "unhealthy"}})
    assert watchdog.airflow_problems({})
    assert "응답 없음" in watchdog.check_airflow("http://127.0.0.1:9/health")[0]
