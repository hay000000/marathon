import { BadgeCheck, ExternalLink } from "lucide-react";
import { COURSES, daysBetween, groupRaces, placeOf, regStatus, safeLink, shortDate, weekday, type Race } from "@/lib/races";
import { cn } from "@/lib/utils";

function Registration({ race, today }: { race: Race; today: string }) {
  const { start, end } = race.registration;
  const status = regStatus(race, today);
  if (status === "open") {
    const left = end ? daysBetween(today, end) : null;
    const urgent = left !== null && left <= 7;
    return (
      <p className={cn("text-sm", urgent ? "text-track-ink" : "text-infield")}>
        <b className="block text-base">
          {left === null ? "접수 중" : left === 0 ? "오늘 접수 마감" : `접수 중, ${left}일 남음`}
        </b>
        {end ? `${shortDate(end)} 마감` : "마감일 미공표"}
      </p>
    );
  }
  const [title, detail] = {
    upcoming: ["접수 예정", start && `${shortDate(start)} 시작`],
    closed: ["접수 마감", end && `${shortDate(end)} 종료`],
    unknown: ["접수 일정 미확인", null],
    past: ["대회 종료", null],
  }[status];
  return (
    <p className="text-sm text-muted-foreground">
      <span className={cn("block text-base", status === "upcoming" && "font-medium text-foreground")}>{title}</span>
      {detail}
    </p>
  );
}

const MAX_COURSES = 6;

export function RaceItem({ race, today }: { race: Race; today: string }) {
  const link = safeLink(race.link_url);
  const extra = race.courses.slice(MAX_COURSES);
  return (
    <li className="grid gap-x-6 gap-y-3 py-4 first:pt-0 last:pb-0 sm:grid-cols-[minmax(0,1fr)_11rem]">
      <div>
        <h4 className="text-lg leading-snug font-bold">
          {link ? (
            <a href={link} target="_blank" rel="noopener noreferrer" className="underline-offset-4 hover:underline">
              {race.name}
              <ExternalLink aria-hidden className="ml-1.5 inline size-3.5 align-baseline text-muted-foreground" />
              <span className="sr-only"> (새 창)</span>
            </a>
          ) : race.name}
        </h4>
        <p className="mt-1 line-clamp-2 text-[15px] text-muted-foreground">
          {race.start_time && <span className="mr-2.5 text-foreground tabular-nums">{race.start_time} 출발</span>}
          {placeOf(race)}
        </p>
        {race.note && <p className="mt-1 text-[15px]">{race.note}</p>}
        <ul aria-label="종목" className="mt-2 flex flex-wrap items-center gap-1.5 text-sm">
          {race.courses.slice(0, MAX_COURSES).map((c, i) => (
            <li
              key={i}
              className={cn(
                "rounded-sm px-2 py-0.5",
                (COURSES as readonly string[]).includes(c) ? "bg-secondary font-medium" : "border text-muted-foreground",
              )}
            >
              {c}
            </li>
          ))}
          {extra.length > 0 && <li className="text-muted-foreground" title={extra.join(", ")}>외 {extra.length}개</li>}
          {race.courses.length === 0 && <li className="text-muted-foreground">종목 미공표</li>}
          {race.major && <li className="ml-1 font-medium text-track-ink">세계 메이저</li>}
          {race.verified && (
            <li className="ml-1 inline-flex items-center gap-1 font-medium text-saturday">
              <BadgeCheck aria-hidden className="size-4" />공식 확인
            </li>
          )}
        </ul>
      </div>
      <Registration race={race} today={today} />
    </li>
  );
}

function DateLabel({ date }: { date: string | null }) {
  if (!date) return <h3 className="font-bold text-muted-foreground">날짜 미정</h3>;
  const day = weekday(date);
  return (
    <h3
      className={cn(
        "flex items-baseline gap-1.5 sm:block",
        day.index === 0 && "text-track-ink",
        day.index === 6 && "text-saturday",
      )}
    >
      <time dateTime={date} className="font-display text-2xl leading-none sm:text-3xl">
        <span className="sm:sr-only">{Number(date.slice(5, 7))}월 </span>
        {Number(date.slice(8))}
        <span className="sm:sr-only">일</span>
      </time>
      <span className="text-sm font-medium sm:mt-1 sm:block">{day.label}요일</span>
    </h3>
  );
}

export function RaceList({ races, today }: { races: Race[]; today: string }) {
  return groupRaces(races).map((m) => (
    <section key={m.month} aria-labelledby={`month-${m.month}`} className="mt-10 first:mt-6">
      <h2 id={`month-${m.month}`} className="flex items-baseline gap-2.5 border-b-2 border-foreground pb-2">
        <span className="font-display text-2xl">{m.month}월</span>
        <span className="text-[15px] text-muted-foreground">{m.count}개 대회</span>
      </h2>
      {m.dates.map((d) => (
        <div key={d.date ?? "tbd"} className="grid gap-x-6 gap-y-3 border-b py-5 sm:grid-cols-[5rem_minmax(0,1fr)]">
          <DateLabel date={d.date} />
          <ul className="divide-y">
            {d.races.map((r) => <RaceItem key={r.id} race={r} today={today} />)}
          </ul>
        </div>
      ))}
    </section>
  ));
}
