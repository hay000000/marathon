"""마라톤 캘린더 API. dbt가 만든 marathon.race_calendar 를 읽기만 합니다."""
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import case, func, or_, select, text
from sqlalchemy.orm import Session

from .config import get_settings
from .db import get_session
from .models import RaceCalendar as RC
from .schemas import Course, Meta, MonthCount, Race, RaceList, RegStatus, Registration, Scope

app = FastAPI(
    title="Marathon Calendar API",
    version="0.1.0",
    description="2027 마라톤 대회 일정. 데이터: Airflow 수집 → dbt `marathon.race_calendar` (매일 갱신)",
)
app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origin_list,
                   allow_methods=["GET"], allow_headers=["*"])

COURSE_COL = {Course.full: RC.has_full, Course.half: RC.has_half, Course.k10: RC.has_10k, Course.k5: RC.has_5k}
ORDER = (RC.race_date.asc().nulls_last(), RC.race_month, RC.name)


def to_race(r: RC) -> Race:
    return Race(
        id=r.race_id, name=r.name, date=r.race_date, month=r.race_month,
        start_time=r.start_time.strftime("%H:%M") if r.start_time else None,
        country=r.country, is_domestic=r.is_domestic, region=r.region, city=r.city, courses=list(r.courses or []),
        registration=Registration(start=r.reg_start, end=r.reg_end, status=r.reg_status),
        verified=r.verified, major=r.major, note=r.note, link_url=r.link_url,
        official_url=r.official_url, official_url_ok=r.official_url_ok, sources=list(r.sources or []),
    )


@app.get("/health", tags=["system"])
def health(db: Session = Depends(get_session)) -> dict:
    db.execute(text("select 1"))
    return {"status": "ok"}


@app.get("/api/races", response_model=RaceList, tags=["races"])
def list_races(
    db: Session = Depends(get_session),
    q: str | None = Query(None, description="대회명·장소 검색"),
    scope: Scope | None = Query(None, description="domestic(국내) / overseas(해외)"),
    region: list[str] = Query([], description="지역 (여러 개 가능), 예: 서울"),
    course: list[Course] = Query([], description="종목 (여러 개면 하나라도 있으면)"),
    month: list[int] = Query([], description="월 1~12 (여러 개 가능)"),
    status: list[RegStatus] = Query([], description="접수 상태 (여러 개 가능)"),
    verified: bool | None = Query(None, description="true면 공식 확인한 대회만"),
    major: bool | None = Query(None, description="true면 메이저 대회만"),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> RaceList:
    cond = []
    if q:
        like = f"%{q.strip()}%"
        cond.append(or_(RC.name.ilike(like), RC.city.ilike(like)))
    if scope:
        cond.append(RC.is_domestic.is_(scope == Scope.domestic))
    if region:
        cond.append(RC.region.in_(region))
    if course:
        cond.append(or_(*(COURSE_COL[c].is_(True) for c in course)))
    if month:
        cond.append(RC.race_month.in_(month))
    if status:
        cond.append(RC.reg_status.in_([s.value for s in status]))
    if verified is not None:
        cond.append(RC.verified.is_(verified))
    if major is not None:
        cond.append(RC.major.is_(major))

    total = db.scalar(select(func.count()).select_from(RC).where(*cond))
    rows = db.scalars(select(RC).where(*cond).order_by(*ORDER).limit(limit).offset(offset)).all()
    return RaceList(total=total or 0, items=[to_race(r) for r in rows])


@app.get("/api/races/{race_id}", response_model=Race, tags=["races"])
def get_race(race_id: str, db: Session = Depends(get_session)) -> Race:
    r = db.get(RC, race_id)
    if r is None:
        raise HTTPException(404, "대회를 찾을 수 없습니다")
    return to_race(r)


@app.get("/api/stats/monthly", response_model=list[MonthCount], tags=["stats"])
def monthly(db: Session = Depends(get_session)) -> list[MonthCount]:
    rows = db.execute(
        select(RC.race_month,
               func.count().filter(RC.is_domestic.is_(True)),
               func.count().filter(RC.is_domestic.is_(False)))
        .group_by(RC.race_month)
    ).all()
    got = {m: (d, o) for m, d, o in rows}
    return [MonthCount(month=m, domestic=got.get(m, (0, 0))[0], overseas=got.get(m, (0, 0))[1]) for m in range(1, 13)]


@app.get("/api/meta", response_model=Meta, tags=["stats"])
def meta(db: Session = Depends(get_session)) -> Meta:
    total, domestic, open_reg, built_at = db.execute(
        select(func.count(), func.count().filter(RC.is_domestic.is_(True)),
               func.count().filter(RC.reg_status == "open"), func.max(RC.built_at))
    ).one()
    regions = db.scalars(
        select(RC.region).where(RC.is_domestic.is_(True)).group_by(RC.region)
        .order_by(case((RC.region == "기타", 1), else_=0), func.count().desc(), RC.region)
    ).all()
    return Meta(total=total, domestic=domestic, overseas=total - domestic, open_registration=open_reg,
                built_at=built_at, regions=list(regions))
