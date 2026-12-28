import type { Meta, Race } from "./races";

const BASE = process.env.MARATHON_API_URL ?? "http://localhost:8000";
const PAGE = 500; // API의 limit 최댓값

async function get<T>(path: string): Promise<T> {
  const res = await fetch(BASE + path, { cache: "no-store", signal: AbortSignal.timeout(8000) });
  if (!res.ok) throw new Error(`${path} 응답 ${res.status}`);
  return res.json();
}

export async function loadRaces(): Promise<{ races: Race[]; meta: Meta }> {
  const page = (offset: number) =>
    get<{ total: number; items: Race[] }>(`/api/races?limit=${PAGE}&offset=${offset}`);
  const [meta, first] = await Promise.all([get<Meta>("/api/meta"), page(0)]);
  const races = first.items;
  while (races.length < first.total) {
    const next = await page(races.length);
    if (!next.items.length) break;
    races.push(...next.items);
  }
  return { races, meta };
}
