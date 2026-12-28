"use client";

import { ChevronLeft, ChevronRight } from "lucide-react";
import { Fragment, useState } from "react";
import { Button } from "@/components/ui/button";
import { calendarWeeks, groupRaces, isoDate, regStatus, shortDate, shortName, weekday, type Race } from "@/lib/races";
import { cn } from "@/lib/utils";
import { RaceItem } from "./race-list";

const WEEKDAYS = ["월", "화", "수", "목", "금", "토", "일"];
const MAX_NAMES = 3;
// 대회 열에 아홉은 주말이라 토·일 칸을 넓게 둡니다
const COLUMNS = "grid grid-cols-7 sm:grid-cols-[repeat(5,minmax(0,1fr))_repeat(2,minmax(0,2.4fr))]";
const weekendColor = (i: number) => (i === 6 ? "text-track-ink" : i === 5 ? "text-saturday" : "");

/** races에는 이 달의 대회만 넘깁니다. */
export function RaceCalendar({ races, month, today, onMonth }: {
  races: Race[];
  month: number;
  today: string;
  onMonth: (month: number) => void;
}) {
  const [picked, setPicked] = useState<string | null>(null);
  const dates = groupRaces(races)[0]?.dates ?? [];
  const byDate = new Map(dates.map((d) => [d.date, d.races]));
  const undated = byDate.get(null) ?? [];

  return (
    <section aria-labelledby="calendar-month" className="mt-6">
      <div className="flex items-center justify-between gap-4">
        <h2 id="calendar-month" className="font-display text-3xl">{month}월</h2>
        <div className="flex gap-2">
          <Button variant="outline" className="size-11 border-input" aria-label="이전 달" disabled={month === 1} onClick={() => onMonth(month - 1)}>
            <ChevronLeft aria-hidden />
          </Button>
          <Button variant="outline" className="size-11 border-input" aria-label="다음 달" disabled={month === 12} onClick={() => onMonth(month + 1)}>
            <ChevronRight aria-hidden />
          </Button>
        </div>
      </div>
      <p className="mt-1 mb-4 text-[15px] text-muted-foreground">
        날짜를 누르면 대회 정보가 펼쳐집니다. <span className="font-medium text-infield">초록색</span>은 접수 중인 대회<span className="sm:hidden">가 있는 날</span>입니다.
      </p>

      <div aria-hidden className={cn(COLUMNS, "border-b-2 border-foreground pb-2 text-sm font-medium")}>
        {WEEKDAYS.map((w, i) => <span key={w} className={cn("px-1.5 sm:px-2", weekendColor(i))}>{w}</span>)}
      </div>

      {calendarWeeks(month).map((week, w) => {
        const open = week.map((day) => (day ? isoDate(month, day) : null)).find((iso) => iso && iso === picked && byDate.has(iso));
        return (
          <Fragment key={w}>
            <div className={cn(COLUMNS, "divide-x border-b")}>
              {week.map((day, i) => {
                if (!day) return <div key={i} />;
                const iso = isoDate(month, day);
                const list = byDate.get(iso);
                if (!list) {
                  return <div key={i} className="min-h-16 p-1.5 text-sm text-muted-foreground sm:min-h-24 sm:p-2">{day}</div>;
                }
                const openCount = list.filter((r) => regStatus(r, today) === "open").length;
                const on = open === iso;
                return (
                  <button
                    key={i}
                    type="button"
                    aria-expanded={on}
                    aria-controls={on ? "calendar-day" : undefined}
                    aria-label={`${shortDate(iso)} ${weekday(iso).label}요일, 대회 ${list.length}개, 접수 중 ${openCount}개`}
                    onClick={() => setPicked(on ? null : iso)}
                    className={cn(
                      "flex min-h-16 min-w-0 flex-col items-stretch p-1.5 text-left -outline-offset-3! sm:min-h-24 sm:p-2",
                      on ? "bg-primary text-primary-foreground" : "hover:bg-muted",
                    )}
                  >
                    <span className={cn("font-display text-lg leading-tight sm:text-xl", !on && weekendColor(i))}>{day}</span>
                    <span className={cn("mt-auto text-sm font-bold sm:hidden", !on && openCount > 0 && "text-infield")}>
                      {list.length}개
                    </span>
                    <span className="mt-1 hidden flex-col gap-1 text-[13px] leading-snug sm:flex">
                      {list.slice(0, MAX_NAMES).map((r) => (
                        <span
                          key={r.id}
                          className={cn(
                            i < 5 ? "line-clamp-2" : "truncate",
                            !on && (regStatus(r, today) === "open" ? "font-medium text-infield" : "text-muted-foreground"),
                          )}
                        >
                          {shortName(r.name)}
                        </span>
                      ))}
                      {list.length > MAX_NAMES && <span className="font-medium">외 {list.length - MAX_NAMES}개</span>}
                    </span>
                  </button>
                );
              })}
            </div>
            {open && (
              <div id="calendar-day" className="border-b bg-muted/50 px-4 py-5 sm:px-6">
                <h3 className="mb-4 font-bold">
                  {shortDate(open)} {weekday(open).label}요일 대회 {byDate.get(open)!.length}개
                </h3>
                <ul className="divide-y">
                  {byDate.get(open)!.map((r) => <RaceItem key={r.id} race={r} today={today} />)}
                </ul>
              </div>
            )}
          </Fragment>
        );
      })}

      {races.length === 0 && (
        <p className="py-6 text-muted-foreground">{month}월에는 조건에 맞는 대회가 없습니다. 다른 달을 누르거나 조건을 빼 보세요.</p>
      )}
      {undated.length > 0 && (
        <div className="mt-8">
          <h3 className="mb-4 font-bold">{month}월 중 날짜 미정</h3>
          <ul className="divide-y">{undated.map((r) => <RaceItem key={r.id} race={r} today={today} />)}</ul>
        </div>
      )}
    </section>
  );
}
