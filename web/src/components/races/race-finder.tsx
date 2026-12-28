"use client";

import { Search, SlidersHorizontal, X } from "lucide-react";
import { useMemo, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Sheet, SheetClose, SheetContent, SheetFooter, SheetHeader, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import {
  EMPTY_FILTERS, SCOPES, STATUSES, filtersToQuery, firstMonth, matchesExceptMonth, regStatus, stampInSeoul,
  type Filters, type Meta, type Race, type View,
} from "@/lib/races";
import { cn } from "@/lib/utils";
import { useMarkFinder } from "./back-link";
import { FilterPanel } from "./filter-panel";
import { MonthLanes } from "./month-lanes";
import { RaceCalendar } from "./race-calendar";
import { RaceList } from "./race-list";

export function RaceFinder({ races, meta, today, initial, initialView }: {
  races: Race[];
  meta: Meta;
  today: string;
  initial: Filters;
  initialView: View;
}) {
  useMarkFinder();
  const [filters, setFilters] = useState(initial);
  const [view, setView] = useState(initialView);

  function change(patch: Partial<Filters>, nextView = view) {
    const next = { ...filters, ...patch };
    setFilters(next);
    setView(nextView);
    // 주소에 남겨 새로고침과 공유가 되게 합니다
    const query = filtersToQuery(next, nextView);
    window.history.replaceState(null, "", query ? `?${query}` : window.location.pathname);
  }
  const reset = () => change(EMPTY_FILTERS);

  const { shown, counts, month } = useMemo(() => {
    const matched = races.filter((r) => matchesExceptMonth(r, filters, today));
    const counts = Array<number>(12).fill(0);
    matched.forEach((r) => counts[r.month - 1]++);
    // 달력은 늘 한 달을 보여 줍니다
    const month = filters.month ?? (view === "calendar" ? firstMonth(counts, today) : null);
    return { counts, month, shown: month ? matched.filter((r) => r.month === month) : matched };
  }, [races, filters, today, view]);

  const openCount = useMemo(() => races.filter((r) => regStatus(r, today) === "open").length, [races, today]);

  const without = (values: string[], v: string) => values.filter((x) => x !== v);
  const applied: { label: string; remove: Partial<Filters> }[] = [
    ...(filters.month && view === "list" ? [{ label: `${filters.month}월`, remove: { month: null } }] : []),
    ...(filters.scope !== "all" ? [{ label: SCOPES[filters.scope], remove: { scope: "all" as const } }] : []),
    ...filters.statuses.map((s) => ({
      label: STATUSES[s as keyof typeof STATUSES], remove: { statuses: without(filters.statuses, s) },
    })),
    ...filters.courses.map((c) => ({ label: c, remove: { courses: without(filters.courses, c) } })),
    ...filters.regions.map((r) => ({ label: r, remove: { regions: without(filters.regions, r) } })),
  ];
  const panelCount = applied.length - (filters.month && view === "list" ? 1 : 0);
  const panel = <FilterPanel filters={filters} regions={meta.regions} onChange={change} />;

  return (
    <>
      <header className="bg-track text-white">
        <div className="mx-auto max-w-6xl px-4 pt-8 sm:px-6 sm:pt-12">
          <h1 className="font-display text-4xl leading-tight sm:text-6xl">2027 마라톤 대회 찾기</h1>
          <p className="mt-2 mb-6 text-base sm:text-lg">
            국내외 대회 {races.length}개 중 {openCount}개가 지금 접수 중입니다. 레인을 누르면 그 달만 볼 수 있습니다.
          </p>
          <MonthLanes counts={counts} selected={month} onSelect={(m) => change({ month: view === "calendar" ? (m ?? month) : m })} />
        </div>
      </header>

      <div className="mx-auto grid max-w-6xl gap-x-12 px-4 pb-20 sm:px-6 lg:grid-cols-[15rem_minmax(0,1fr)]">
        <aside aria-label="필터" className="sticky top-0 hidden max-h-dvh self-start overflow-y-auto p-1 py-8 lg:block">
          {panel}
        </aside>

        <main>
          <div className="sticky top-0 z-10 -mx-4 flex gap-2 bg-background px-4 py-3 sm:-mx-6 sm:px-6 lg:mx-0 lg:px-0 lg:pt-8">
            <div className="relative flex-1">
              <Search aria-hidden className="absolute top-3 left-3 size-5 text-muted-foreground" />
              <Input
                type="search"
                aria-label="대회 이름이나 장소 검색"
                placeholder="대회 이름이나 장소"
                value={filters.q}
                onChange={(e) => change({ q: e.target.value })}
                className="h-11 pl-10 text-base md:text-base"
              />
            </div>
            <Sheet>
              <SheetTrigger render={<Button variant="outline" className="h-11 border-input px-4 text-base lg:hidden" />}>
                <SlidersHorizontal aria-hidden />
                필터{panelCount > 0 && ` ${panelCount}`}
              </SheetTrigger>
              <SheetContent side="bottom" className="max-h-[85dvh] gap-0 rounded-t-lg">
                <SheetHeader><SheetTitle className="text-lg font-bold">필터</SheetTitle></SheetHeader>
                <div className="overflow-y-auto px-4 pb-4">{panel}</div>
                <SheetFooter className="border-t">
                  <SheetClose render={<Button className="h-12 text-base" />}>대회 {shown.length}개 보기</SheetClose>
                </SheetFooter>
              </SheetContent>
            </Sheet>
          </div>

          <div className="mt-1 flex flex-wrap items-center gap-2">
            <div role="group" aria-label="보기 방식" className="mr-2 flex rounded-md bg-secondary p-1">
              {([["list", "목록"], ["calendar", "달력"]] as const).map(([key, label]) => (
                <button
                  key={key}
                  type="button"
                  aria-pressed={view === key}
                  onClick={() => change({}, key)}
                  className={cn("h-9 rounded-sm px-4 text-[15px]", view === key ? "bg-background font-bold" : "text-muted-foreground hover:text-foreground")}
                >
                  {label}
                </button>
              ))}
            </div>
            <p role="status" className="mr-1 font-bold">{view === "calendar" && `${month}월 `}대회 {shown.length}개</p>
            {applied.map(({ label, remove }) => (
              <button
                key={label}
                type="button"
                aria-label={`${label} 조건 빼기`}
                onClick={() => change(remove)}
                className="flex h-9 items-center gap-1 rounded-md bg-secondary px-2.5 text-sm hover:bg-border"
              >
                {label}<X aria-hidden className="size-3.5" />
              </button>
            ))}
            {(applied.length > 0 || filters.q) && (
              <button type="button" onClick={reset} className="h-9 px-1 text-sm underline underline-offset-4">
                조건 모두 지우기
              </button>
            )}
          </div>

          {view === "calendar" && month ? (
            <RaceCalendar races={shown} month={month} today={today} onMonth={(m) => change({ month: m })} />
          ) : shown.length > 0 ? (
            <RaceList races={shown} today={today} />
          ) : (
            <div className="py-16">
              <p className="text-lg font-bold">조건에 맞는 대회가 없습니다</p>
              <p className="mt-1 text-muted-foreground">위에서 조건을 하나씩 빼거나 모두 지워 보세요.</p>
            </div>
          )}
        </main>
      </div>

      <footer className="border-t">
        <div className="mx-auto max-w-6xl space-y-1 px-4 py-8 text-sm text-muted-foreground sm:px-6">
          <p>‘공식 확인’은 공식 사이트에서 날짜를 직접 확인한 대회입니다. 다른 대회는 일정이 다를 수 있으니 접수 전에 공식 공지를 확인하세요.</p>
          {meta.built_at && <p>데이터 기준 {stampInSeoul(meta.built_at)}</p>}
        </div>
      </footer>
    </>
  );
}
