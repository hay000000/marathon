import assert from "node:assert/strict";
import { test } from "node:test";
import {
  EMPTY_FILTERS, calendarWeeks, daysBetween, filtersToQuery, firstMonth, fullDate, groupRaces, keyDates, linkKind, matchesExceptMonth, parseFilters, parseView,
  placeOf, regStatus, safeLink, shortName, stampInSeoul, todayInSeoul, weekday, whenLabel, type Race,
} from "./races.ts";

const race = (over: Partial<Race> = {}): Race => ({
  id: "a", name: "서울마라톤", date: "2027-03-21", month: 3, start_time: null, country: "KR",
  is_domestic: true, region: "서울", city: "광화문광장", courses: ["풀", "10K"],
  registration: { start: "2026-12-01", end: "2026-12-31", status: "open" },
  verified: false, major: false, note: null, link_url: null, official_url: null, ...over,
});
const reg = (start: string | null, end: string | null) => race({ registration: { start, end, status: "" } });

test("접수 상태는 시작일과 마감일 당일을 접수 중으로 본다", () => {
  assert.equal(regStatus(reg("2026-12-24", "2026-12-24"), "2026-12-24"), "open");
  assert.equal(regStatus(reg("2026-12-25", null), "2026-12-24"), "upcoming");
  assert.equal(regStatus(reg("2026-12-01", "2026-12-23"), "2026-12-24"), "closed");
  assert.equal(regStatus(reg("2026-12-01", null), "2026-12-24"), "open");
  assert.equal(regStatus(reg(null, null), "2026-12-24"), "unknown");
  assert.equal(regStatus(race(), "2027-03-21"), "closed");
  assert.equal(regStatus(race(), "2027-03-22"), "past");
});

test("오늘은 한국 시간 기준이다", () => {
  assert.equal(todayInSeoul(new Date("2026-12-24T15:30:00Z")), "2026-12-25");
  assert.equal(daysBetween("2026-12-24", "2027-01-01"), 8);
  assert.equal(stampInSeoul("2026-12-24T01:08:19Z"), "2026년 12월 24일 10:08");
  assert.equal(weekday("2027-03-21").label, "일");
});

test("필터는 주소로 바꿨다가 되돌려도 같고, 모르는 값은 버린다", () => {
  const f = { ...EMPTY_FILTERS, q: "춘천", month: 3, regions: ["서울", "경기"], courses: ["풀"], statuses: ["open"] };
  const p = new URLSearchParams(filtersToQuery(f));
  const params = Object.fromEntries([...new Set(p.keys())].map((k) => [k, p.getAll(k)]));
  assert.deepEqual(parseFilters(params, ["서울", "경기"]), f);
  assert.deepEqual(
    parseFilters({ month: "13", scope: "toString", region: "화성", course: "1K", status: "past" }, ["서울"]),
    EMPTY_FILTERS,
  );
});

test("조건끼리는 모두, 같은 조건 안에서는 하나라도 맞으면 된다", () => {
  const ok = (over: object) => matchesExceptMonth(race(), { ...EMPTY_FILTERS, ...over }, "2026-12-24");
  assert.ok(ok({}));
  assert.ok(ok({ courses: ["하프", "10K"], regions: ["서울"] }));
  assert.ok(!ok({ courses: ["하프"], regions: ["서울"] }));
  assert.ok(ok({ q: "광화문 마라톤" }));
  assert.ok(!ok({ q: "춘천" }));
  assert.ok(!ok({ scope: "overseas" }));
});

test("날짜 미정은 그 달의 맨 뒤로 묶는다", () => {
  const g = groupRaces([race({ month: 10, date: null }), race({ month: 10, date: "2027-10-10" }), race()]);
  assert.deepEqual(g.map((m) => [m.month, m.count]), [[3, 1], [10, 2]]);
  assert.deepEqual(g[1].dates.map((d) => d.date), ["2027-10-10", null]);
});

test("달력은 월요일부터 시작하고 그 달의 날짜를 모두 담는다", () => {
  assert.deepEqual(calendarWeeks(1)[0], [null, null, null, null, 1, 2, 3]);
  assert.deepEqual(calendarWeeks(2).map((w) => w.length), [7, 7, 7, 7]);
  assert.equal(calendarWeeks(8).length, 6);
  for (let m = 1; m <= 12; m++) {
    const days = calendarWeeks(m).flat().filter((d) => d !== null);
    assert.deepEqual(days, days.map((_, i) => i + 1));
  }
});

test("달력의 첫 달은 앞으로 대회가 있는 달이다", () => {
  const counts = [2, 0, 0, 5, 0, 0, 0, 0, 0, 0, 0, 0];
  assert.equal(firstMonth(counts, "2026-12-28"), 1);
  assert.equal(firstMonth(counts, "2027-02-10"), 4);
  assert.equal(firstMonth(counts, "2027-06-10"), 6);
});

test("달력 칸의 대회 이름은 앞머리만 뺀다", () => {
  assert.equal(shortName("제31회 2027 오키나와마라톤"), "오키나와마라톤");
  assert.equal(shortName("2027 새해일출런"), "새해일출런");
  assert.equal(shortName("서울마라톤 (제97회 동아마라톤)"), "서울마라톤 (제97회 동아마라톤)");
});

test("보기 방식은 주소에 남는다", () => {
  assert.equal(filtersToQuery({ ...EMPTY_FILTERS, month: 3 }, "calendar"), "view=calendar&month=3");
  assert.equal(parseView({ view: "calendar" }), "calendar");
  assert.equal(parseView({ view: "x" }), "list");
});

test("상세의 날짜는 오늘을 끼워 순서대로 놓고, 모르는 날짜는 뺀다", () => {
  const labels = (r: Race, today: string) => keyDates(r, today).map((d) => d.label);
  assert.deepEqual(labels(race(), "2026-12-28"), ["접수 시작", "오늘", "접수 마감", "대회일"]);
  assert.deepEqual(labels(race(), "2026-12-31"), ["접수 시작", "오늘", "접수 마감", "대회일"]);
  assert.deepEqual(labels(race({ date: null, registration: { start: null, end: null, status: "" } }), "2026-12-28"), ["오늘"]);
  assert.equal(whenLabel("2026-12-28", "2026-12-31"), "3일 남음");
  assert.equal(whenLabel("2026-12-28", "2026-12-28"), "오늘");
  assert.equal(whenLabel("2026-12-28", "2026-12-01"), "27일 전");
  assert.equal(fullDate(race()), "2027년 3월 21일 일요일");
  assert.equal(fullDate(race({ date: null, month: 10 })), "2027년 10월 중, 날짜 미정");
});

test("모음 사이트 링크를 공식 사이트로 부르지 않는다", () => {
  const kind = (link_url: string, official_url: string | null, verified: boolean) => linkKind({ link_url, official_url, verified });
  assert.equal(kind("https://a.kr", "https://a.kr", false), "official");
  assert.equal(kind("https://b.kr", "https://a.kr", true), "verified");
  assert.equal(kind("https://b.kr", null, false), "listing");
});

test("장소와 링크", () => {
  assert.equal(placeOf(race()), "서울 광화문광장");
  assert.equal(placeOf(race({ city: "춘천", region: "기타" })), "춘천");
  assert.equal(placeOf(race({ city: null, region: "기타" })), "장소 미공표");
  assert.equal(safeLink("javascript:alert(1)"), null);
});
