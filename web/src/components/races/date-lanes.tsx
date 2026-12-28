import { keyDates, shortDate, weekday, whenLabel, type Race } from "@/lib/races";
import { cn } from "@/lib/utils";

/** 접수와 대회 날짜를 순서대로 레인에 놓고, 오늘 레인을 흰색으로 칠합니다. */
export function DateLanes({ race, today }: { race: Race; today: string }) {
  const dates = keyDates(race, today);
  if (dates.length === 1) return null; // 알려진 날짜가 없으면 오늘만 남습니다
  return (
    <ol aria-label="주요 날짜" className="grid auto-cols-fr grid-flow-col border-r-2 border-white/80">
      {dates.map(({ label, date }) => {
        const isToday = label === "오늘";
        const past = date < today;
        return (
          <li
            key={label}
            className={cn(
              "border-l-2 border-white/80 px-1.5 pt-5 pb-5 sm:px-5 sm:pt-8 sm:pb-7",
              isToday && "bg-white text-[#a02c1f]",
            )}
          >
            <p className="text-sm font-medium sm:text-base">{label}</p>
            <p className="mt-1 font-display text-[15px] leading-tight whitespace-nowrap min-[400px]:text-lg sm:text-3xl">
              <time dateTime={date}>{shortDate(date)}</time>
            </p>
            <p className="mt-1 text-xs sm:text-[15px]">
              {weekday(date).label}요일
              {!isToday && <span className={cn("block", !past && "font-bold")}>{whenLabel(today, date)}</span>}
            </p>
          </li>
        );
      })}
    </ol>
  );
}
