"""dbt가 만든 marathon.race_calendar (읽기 전용). 컬럼 설명은 pipeline/dbt/models/marts/_marts.yml."""
from datetime import date, datetime, time

from sqlalchemy import ARRAY, Boolean, Date, DateTime, Integer, Text, Time
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class RaceCalendar(Base):
    __tablename__ = "race_calendar"
    __table_args__ = {"schema": "marathon"}

    race_id: Mapped[str] = mapped_column(Text, primary_key=True)
    race_key: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(Text)
    race_date: Mapped[date | None] = mapped_column(Date)
    race_month: Mapped[int] = mapped_column(Integer)
    start_time: Mapped[time | None] = mapped_column(Time)
    country: Mapped[str] = mapped_column(Text)
    is_domestic: Mapped[bool] = mapped_column(Boolean)
    region: Mapped[str] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(Text)
    courses: Mapped[list[str]] = mapped_column(ARRAY(Text))
    has_full: Mapped[bool] = mapped_column(Boolean)
    has_half: Mapped[bool] = mapped_column(Boolean)
    has_10k: Mapped[bool] = mapped_column(Boolean)
    has_5k: Mapped[bool] = mapped_column(Boolean)
    reg_start: Mapped[date | None] = mapped_column(Date)
    reg_end: Mapped[date | None] = mapped_column(Date)
    reg_status: Mapped[str] = mapped_column(Text)
    organizer: Mapped[str | None] = mapped_column(Text)
    official_url: Mapped[str | None] = mapped_column(Text)
    official_url_ok: Mapped[bool] = mapped_column(Boolean)
    verified: Mapped[bool] = mapped_column(Boolean)
    major: Mapped[bool] = mapped_column(Boolean)
    note: Mapped[str | None] = mapped_column(Text)
    link_url: Mapped[str | None] = mapped_column(Text)
    sources: Mapped[list[str]] = mapped_column(ARRAY(Text))
    source_count: Mapped[int] = mapped_column(Integer)
    built_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
