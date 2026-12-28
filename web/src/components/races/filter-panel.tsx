import type { ReactNode } from "react";
import { COURSES, SCOPES, STATUSES, type Filters, type Scope } from "@/lib/races";
import { cn } from "@/lib/utils";

function Chip({ on, onClick, children }: { on: boolean; onClick: () => void; children: ReactNode }) {
  return (
    <button
      type="button"
      aria-pressed={on}
      onClick={onClick}
      className={cn(
        "h-11 rounded-md border px-3.5 text-[15px] lg:h-9 lg:px-3 lg:text-sm",
        on ? "border-primary bg-primary font-medium text-primary-foreground" : "border-input hover:bg-muted",
      )}
    >
      {children}
    </button>
  );
}

function Group({ title, children }: { title: string; children: ReactNode }) {
  return (
    <fieldset>
      <legend className="mb-2 text-sm font-bold">{title}</legend>
      <div className="flex flex-wrap gap-1.5">{children}</div>
    </fieldset>
  );
}

const toggle = (values: string[], v: string) =>
  values.includes(v) ? values.filter((x) => x !== v) : [...values, v];

export function FilterPanel({ filters, regions, onChange }: {
  filters: Filters;
  regions: string[];
  onChange: (patch: Partial<Filters>) => void;
}) {
  return (
    <div className="flex flex-col gap-6">
      <Group title="개최지">
        {(Object.keys(SCOPES) as Scope[]).map((s) => (
          <Chip
            key={s}
            on={filters.scope === s}
            // 해외에는 국내 지역이 없으므로 함께 비웁니다
            onClick={() => onChange(s === "overseas" ? { scope: s, regions: [] } : { scope: s })}
          >
            {SCOPES[s]}
          </Chip>
        ))}
      </Group>
      <Group title="접수 상태">
        {Object.entries(STATUSES).map(([key, label]) => (
          <Chip key={key} on={filters.statuses.includes(key)} onClick={() => onChange({ statuses: toggle(filters.statuses, key) })}>
            {label}
          </Chip>
        ))}
      </Group>
      <Group title="종목">
        {COURSES.map((c) => (
          <Chip key={c} on={filters.courses.includes(c)} onClick={() => onChange({ courses: toggle(filters.courses, c) })}>
            {c}
          </Chip>
        ))}
      </Group>
      {filters.scope !== "overseas" && (
        <Group title="국내 지역">
          {regions.map((r) => (
            <Chip key={r} on={filters.regions.includes(r)} onClick={() => onChange({ regions: toggle(filters.regions, r) })}>
              {r}
            </Chip>
          ))}
        </Group>
      )}
    </div>
  );
}
