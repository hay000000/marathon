// 대회 데이터 형식(api/README.md 기준)과 접수 상태·필터 계산. 화면과 무관한 순수 함수만 둡니다.

export type Race = {
  id: string;
  name: string;
  date: string | null;
  month: number;
  start_time: string | null;
  country: string;
  is_domestic: boolean;
  region: string;
  city: string | null;
  courses: string[];
  registration: { start: string | null; end: string | null; status: string };
  verified: boolean;
  major: boolean;
  note: string | null;
  link_url: string | null;
  official_url: string | null;
};

export type Meta = { total: number; built_at: string | null; regions: string[] };

export const COURSES = ["풀", "하프", "10K", "5K"] as const;
export const SCOPES = { all: "전체", domestic: "국내", overseas: "해외" } as const;
export const STATUSES = {
  open: "접수 중",
  upcoming: "접수 예정",
  closed: "접수 마감",
  unknown: "일정 미확인",
} as const;

export type Scope = keyof typeof SCOPES;
export type RegStatus = keyof typeof STATUSES | "past";

const DAY = 86_400_000;
const utc = (iso: string) => Date.parse(`${iso}T00:00:00Z`);

/** 한국 시간 기준 오늘 (YYYY-MM-DD) */
export function todayInSeoul(now = new Date()): string {
  return new Intl.DateTimeFormat("sv-SE", { timeZone: "Asia/Seoul" }).format(now);
}

/** 서버와 브라우저의 언어 데이터가 달라도 같은 글자가 나오게 직접 만듭니다. */
export function stampInSeoul(iso: string): string {
  const time = new Intl.DateTimeFormat("sv-SE", { timeZone: "Asia/Seoul", hour: "2-digit", minute: "2-digit" });
  const date = todayInSeoul(new Date(iso));
  return `${date.slice(0, 4)}년 ${shortDate(date)} ${time.format(new Date(iso))}`;
}

export const daysBetween = (from: string, to: string) => Math.round((utc(to) - utc(from)) / DAY);

export function weekday(iso: string) {
  const index = new Date(utc(iso)).getUTCDay();
  return { index, label: "일월화수목금토"[index] };
}

export function shortDate(iso: string) {
  const [, m, d] = iso.split("-").map(Number);
  return `${m}월 ${d}일`;
}

const YEAR = 2027;
export const isoDate = (month: number, day: number) =>
  `${YEAR}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;

/** 월요일부터 시작하는 주 단위 날짜. 그 달이 아닌 칸은 null입니다. */
export function calendarWeeks(month: number): (number | null)[][] {
  const lead = (weekday(isoDate(month, 1)).index + 6) % 7;
  const days = new Date(Date.UTC(YEAR, month, 0)).getUTCDate();
  return Array.from({ length: Math.ceil((lead + days) / 7) }, (_, w) =>
    Array.from({ length: 7 }, (_, i) => {
      const day = w * 7 + i - lead + 1;
      return day >= 1 && day <= days ? day : null;
    }),
  );
}

/** 달력 칸에서는 모두 같은 앞머리(2027, 제12회)를 빼고 보여 줍니다. */
export const shortName = (name: string) => name.replace(/^(?:(?:2027년?|제\s*\d+회)\s+)+(?=\S)/, "");

/** 날짜가 정해졌으면 "2027년 3월 21일 일요일" */
export const fullDate = (race: Pick<Race, "date" | "month">) =>
  race.date
    ? `${race.date.slice(0, 4)}년 ${shortDate(race.date)} ${weekday(race.date).label}요일`
    : `${YEAR}년 ${race.month}월 중, 날짜 미정`;

export function whenLabel(today: string, date: string): string {
  const n = daysBetween(today, date);
  return n === 0 ? "오늘" : n > 0 ? `${n}일 남음` : `${-n}일 전`;
}

/** 알려진 날짜와 오늘을 시간 순으로 놓습니다. 같은 날이면 오늘이 앞입니다. */
export function keyDates(race: Pick<Race, "date" | "registration">, today: string) {
  const { start, end } = race.registration;
  return [
    { label: "오늘", date: today },
    { label: "접수 시작", date: start },
    { label: "접수 마감", date: end },
    { label: "대회일", date: race.date },
  ]
    .filter((d): d is { label: string; date: string } => d.date !== null)
    .sort((a, b) => a.date.localeCompare(b.date));
}

/** 링크가 공식 사이트인지, 날짜를 확인한 페이지인지, 일정 모음 사이트인지 */
export const linkKind = (race: Pick<Race, "link_url" | "official_url" | "verified">) =>
  race.link_url === race.official_url ? "official" : race.verified ? "verified" : "listing";

/** API의 status는 하루 한 번 계산된 값이라, 오늘 날짜로 다시 계산합니다. */
export function regStatus(race: Pick<Race, "date" | "registration">, today: string): RegStatus {
  const { start, end } = race.registration;
  if (race.date && race.date < today) return "past";
  if (end && today > end) return "closed";
  if (start && today < start) return "upcoming";
  if (start) return "open";
  return "unknown";
}

export type View = "list" | "calendar";
export const parseView = (params: Params): View => (list(params.view)[0] === "calendar" ? "calendar" : "list");

export type Filters = {
  q: string;
  scope: Scope;
  month: number | null;
  regions: string[];
  courses: string[];
  statuses: string[];
};

export const EMPTY_FILTERS: Filters = {
  q: "", scope: "all", month: null, regions: [], courses: [], statuses: [],
};

type Params = Record<string, string | string[] | undefined>;
const list = (v: string | string[] | undefined) => [...new Set(v === undefined ? [] : [v].flat())];

/** 주소창의 값을 필터로 바꿉니다. 모르는 값은 버립니다. */
export function parseFilters(params: Params, regions: string[]): Filters {
  const scope = list(params.scope)[0] ?? "";
  const month = Number(list(params.month)[0]);
  return {
    q: list(params.q)[0] ?? "",
    scope: Object.hasOwn(SCOPES, scope) ? (scope as Scope) : "all",
    month: Number.isInteger(month) && month >= 1 && month <= 12 ? month : null,
    regions: list(params.region).filter((r) => regions.includes(r)),
    courses: list(params.course).filter((c) => (COURSES as readonly string[]).includes(c)),
    statuses: list(params.status).filter((s) => Object.hasOwn(STATUSES, s)),
  };
}

export function filtersToQuery(f: Filters, view: View = "list"): string {
  const p = new URLSearchParams();
  if (view !== "list") p.set("view", view);
  if (f.q.trim()) p.set("q", f.q.trim());
  if (f.scope !== "all") p.set("scope", f.scope);
  if (f.month) p.set("month", String(f.month));
  f.regions.forEach((r) => p.append("region", r));
  f.courses.forEach((c) => p.append("course", c));
  f.statuses.forEach((s) => p.append("status", s));
  return p.toString();
}

/** 월을 고르지 않았을 때 달력이 처음 보여 줄 달: 앞으로 대회가 있는 첫 달 */
export function firstMonth(counts: number[], today: string): number {
  const from = today < `${YEAR}-01-01` ? 0 : today > `${YEAR}-12-31` ? 11 : Number(today.slice(5, 7)) - 1;
  const next = counts.findIndex((n, i) => i >= from && n > 0);
  return (next < 0 ? from : next) + 1;
}

/** 월을 뺀 조건. 레인의 월별 개수는 이 결과로 셉니다. */
export function matchesExceptMonth(race: Race, f: Filters, today: string): boolean {
  if (f.scope !== "all" && race.is_domestic !== (f.scope === "domestic")) return false;
  if (f.regions.length && !f.regions.includes(race.region)) return false;
  if (f.courses.length && !f.courses.some((c) => race.courses.includes(c))) return false;
  if (f.statuses.length && !f.statuses.includes(regStatus(race, today))) return false;
  const text = `${race.name} ${race.city ?? ""} ${race.region}`.toLowerCase();
  return f.q.toLowerCase().split(/\s+/).every((word) => text.includes(word));
}

export type DateGroup = { date: string | null; races: Race[] };
export type MonthGroup = { month: number; count: number; dates: DateGroup[] };

/** 월 → 날짜 순으로 묶습니다. 날짜 미정은 그 달의 맨 뒤에 둡니다. */
export function groupRaces(races: Race[]): MonthGroup[] {
  const sorted = [...races].sort(
    (a, b) => a.month - b.month || (a.date ?? "9999").localeCompare(b.date ?? "9999"),
  );
  const months: MonthGroup[] = [];
  for (const race of sorted) {
    let m = months.at(-1);
    if (m?.month !== race.month) months.push((m = { month: race.month, count: 0, dates: [] }));
    let d = m.dates.at(-1);
    if (!d || d.date !== race.date) m.dates.push((d = { date: race.date, races: [] }));
    d.races.push(race);
    m.count++;
  }
  return months;
}

export function placeOf(race: Race): string {
  if (!race.city) return race.is_domestic && race.region !== "기타" ? race.region : "장소 미공표";
  const skip = !race.is_domestic || race.region === "기타" || race.city.includes(race.region);
  return skip ? race.city : `${race.region} ${race.city}`;
}

/** 수집한 링크라서 http(s)만 허용합니다. */
export const safeLink = (url: string | null) => (url && /^https?:\/\//i.test(url) ? url : null);
