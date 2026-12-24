"""실제 DB(marathon.race_calendar)에 붙어 확인합니다. DB에 못 붙으면 건너뜁니다."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import get_engine
from app.main import app

try:
    with get_engine().connect() as c:
        c.execute(text("select 1 from marathon.race_calendar limit 1"))
except Exception as e:  # noqa: BLE001
    pytest.skip(f"DB에 붙을 수 없음: {e}", allow_module_level=True)

client = TestClient(app)


def races(**params):
    r = client.get("/api/races", params=params)
    assert r.status_code == 200, r.text
    return r.json()


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_list_matches_meta_and_is_sorted():
    meta = client.get("/api/meta").json()
    body = races(limit=500)
    assert body["total"] == meta["total"] == len(body["items"]) > 0
    dated = [x["date"] for x in body["items"] if x["date"]]
    assert dated == sorted(dated)
    assert meta["domestic"] + meta["overseas"] == meta["total"]


def test_filters():
    dom = races(scope="domestic", limit=500)
    assert dom["items"] and all(x["is_domestic"] for x in dom["items"])
    full = races(course="full", limit=500)
    assert all("풀" in x["courses"] for x in full["items"])
    both = races(course=["full", "half"], limit=500)
    assert both["total"] >= full["total"]
    seoul = races(region="서울", month=3, limit=500)
    assert all(x["region"] == "서울" and x["month"] == 3 for x in seoul["items"])
    majors = races(major="true")
    assert majors["total"] >= 1 and all(x["major"] for x in majors["items"])
    opened = races(status="open", limit=500)
    assert all(x["registration"]["status"] == "open" for x in opened["items"])


def test_paging_and_detail():
    page = races(limit=5, offset=5)
    assert len(page["items"]) == 5
    rid = page["items"][0]["id"]
    assert client.get(f"/api/races/{rid}").json()["id"] == rid
    assert client.get("/api/races/nope").status_code == 404


def test_monthly_has_12_months():
    m = client.get("/api/stats/monthly").json()
    assert [x["month"] for x in m] == list(range(1, 13))
    total = client.get("/api/meta").json()["total"]
    assert sum(x["domestic"] + x["overseas"] for x in m) == total


def test_bad_params_are_rejected():
    assert client.get("/api/races", params={"course": "marathon"}).status_code == 422
    assert client.get("/api/races", params={"limit": 0}).status_code == 422
