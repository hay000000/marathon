"""수집 결과가 평소와 다른지 판단합니다 (급감, 실패 과다, 기록 없음).

수집기는 사이트가 막히거나 HTML이 바뀌어도 오류 없이 0건으로 끝날 수 있습니다.
그래서 '태스크가 성공했는가'가 아니라 '평소만큼 읽었는가'를 봅니다.
"""
from __future__ import annotations

from statistics import median

SOURCES = ("manual", "runpick", "runningwikii")
BASELINE_RUNS = 5       # 최근 정상 실행 몇 번의 중앙값과 비교할지
MIN_RATIO = 0.8         # 연도별 목록은 줄어들 일이 거의 없어 20% 넘게 줄면 이상으로 봅니다
MAX_FAILED_RATIO = 0.1  # 받은 페이지 가운데 읽기 실패 비율


def judge(run: dict | None, baseline: list[int]) -> str | None:
    """한 출처의 이번 실행이 이상하면 이유를, 정상이면 None을 돌려줍니다."""
    if run is None:
        return "수집 기록 없음 (태스크가 중간에 실패)"
    if run["parsed"] == 0:
        return "읽은 대회 0개"
    if run["failed"] > MAX_FAILED_RATIO * run["pages"]:
        return f"실패 과다: {run['pages']}페이지 중 {run['failed']}개"
    if baseline:
        usual = median(baseline)
        if run["parsed"] < MIN_RATIO * usual:
            return f"급감: 평소 {usual:g}개 → {run['parsed']}개"
    return None


def check_run(conn, run_id: str) -> dict[str, str]:
    """이번 실행을 출처별로 판단해 collect_run에 남기고, 이상한 출처 {source: 이유}를 돌려줍니다."""
    problems: dict[str, str] = {}
    with conn.cursor() as cur:
        for source in SOURCES:
            cur.execute(
                """select id, pages, parsed, failed from marathon.collect_run
                   where run_id = %s and source = %s order by id desc limit 1""", [run_id, source])
            row = cur.fetchone()
            run = dict(zip(["id", "pages", "parsed", "failed"], row)) if row else None
            baseline: list[int] = []
            if source != "manual":  # 손으로 정리한 목록은 사람이 일부러 줄일 수 있습니다
                # 이상으로 판단한 실행은 기준에서 뺍니다. 넣으면 며칠 뒤 나쁜 값이 '평소'가 되어 경고가 꺼집니다
                cur.execute(
                    """select parsed from marathon.collect_run
                       where source = %s and run_id <> %s and parsed > 0
                         and (check_status is null or check_status = 'ok')
                       order by id desc limit %s""", [source, run_id, BASELINE_RUNS])
                baseline = [r[0] for r in cur.fetchall()]
            reason = judge(run, baseline)
            if reason:
                problems[source] = reason
            if run:
                cur.execute("update marathon.collect_run set check_status = %s, check_note = %s where id = %s",
                            ["alert" if reason else "ok", reason, run["id"]])
    conn.commit()
    return problems
