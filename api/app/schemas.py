"""API 응답 모양. 화면(web/)이 이 모양을 기준으로 만듭니다."""
import datetime as dt
from enum import Enum

from pydantic import BaseModel, Field


class Course(str, Enum):
    full = "full"
    half = "half"
    k10 = "10k"
    k5 = "5k"


class RegStatus(str, Enum):
    upcoming = "upcoming"  # 접수 전
    open = "open"          # 접수 중 (마감일 미공표 포함)
    closed = "closed"      # 마감
    unknown = "unknown"    # 정보 없음


class Scope(str, Enum):
    domestic = "domestic"
    overseas = "overseas"


class Registration(BaseModel):
    start: dt.date | None = Field(description="접수 시작일")
    end: dt.date | None = Field(description="접수 마감일 (미공표면 null)")
    status: RegStatus = Field(description="데이터를 만든 날 기준 접수 상태")


class Race(BaseModel):
    id: str = Field(description="대회 id. '내 대회' 저장에 쓰고, races.js의 id와 같습니다")
    name: str
    date: dt.date | None = Field(description="대회일 (미정이면 null, month만 있음)")
    month: int = Field(ge=1, le=12)
    start_time: str | None = Field(description="출발 시각 HH:MM")
    country: str = Field(description="KR, 해외는 JP·US 같은 나라 코드 또는 INT(나라 미상)")
    is_domestic: bool
    region: str = Field(description="국내 지역(서울, 경기 ...), 정보 없으면 '기타', 해외는 '해외'")
    city: str | None
    courses: list[str] = Field(description="풀, 하프, 10K, 5K, 그 밖은 원래 표기")
    registration: Registration
    verified: bool = Field(description="사람이 공식 사이트에서 날짜를 확인함")
    major: bool = Field(description="세계 메이저 마라톤")
    note: str | None
    link_url: str | None = Field(description="사람이 누를 링크 (공식 확인 출처 → 열리는 공식 링크 → 수집한 페이지)")
    official_url: str | None
    official_url_ok: bool
    sources: list[str] = Field(description="출처: manual(손으로 정리), runpick, runningwikii")


class RaceList(BaseModel):
    total: int = Field(description="필터에 맞는 전체 수 (limit·offset 적용 전)")
    items: list[Race]


class MonthCount(BaseModel):
    month: int
    domestic: int
    overseas: int


class Meta(BaseModel):
    total: int
    domestic: int
    overseas: int
    open_registration: int
    built_at: dt.datetime | None = Field(description="dbt가 race_calendar를 만든 시각 (데이터 기준 시각)")
    regions: list[str]
