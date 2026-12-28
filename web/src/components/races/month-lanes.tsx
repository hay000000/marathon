import { cn } from "@/lib/utils";

/** 육상 트랙의 레인 번호를 월로 씁니다. 흰 막대의 길이는 그 달의 대회 수입니다. */
export function MonthLanes({ counts, selected, onSelect }: {
  counts: number[];
  selected: number | null;
  onSelect: (month: number | null) => void;
}) {
  const max = Math.max(1, ...counts);
  return (
    <div role="group" aria-label="월별 대회 수" className="grid grid-cols-12 border-r-2 border-white/80">
      {counts.map((count, i) => {
        const month = i + 1;
        const on = selected === month;
        return (
          <button
            key={month}
            type="button"
            aria-pressed={on}
            aria-label={`${month}월 대회 ${count}개`}
            onClick={() => onSelect(on ? null : month)}
            className={cn(
              "flex flex-col items-center border-l-2 border-white/80 pb-3 -outline-offset-4! focus-visible:outline-white!",
              on ? "bg-white text-[#a02c1f] focus-visible:outline-[#a02c1f]!" : "text-white hover:bg-white/15",
            )}
          >
            <span className="flex h-28 w-full flex-col items-center justify-end sm:h-40">
              <span className="mb-1 text-sm font-medium tabular-nums">{count}</span>
              <span
                className={cn("w-2.5 transition-[height] duration-300 sm:w-5", on ? "bg-[#a02c1f]" : "bg-white")}
                style={{ height: `${(count / max) * 78}%` }}
              />
            </span>
            <span className={cn("mb-2 h-0.5 w-full", on ? "bg-[#a02c1f]" : "bg-white/80")} />
            <span className="font-display text-lg leading-none whitespace-nowrap sm:text-5xl">{month}</span>
            <span className="mt-1 text-xs sm:text-sm">월</span>
          </button>
        );
      })}
    </div>
  );
}
