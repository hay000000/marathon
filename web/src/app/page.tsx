import { Suspense } from "react";
import { LoadError } from "@/components/races/load-error";
import { RaceFinder } from "@/components/races/race-finder";
import { loadRaces } from "@/lib/api";
import { parseFilters, parseView, todayInSeoul } from "@/lib/races";

export default function Page({ searchParams }: PageProps<"/">) {
  return (
    <Suspense fallback={<Loading />}>
      <Races searchParams={searchParams} />
    </Suspense>
  );
}

function Loading() {
  return (
    <div className="min-h-96 bg-track text-white">
      <div className="mx-auto max-w-6xl px-4 pt-8 sm:px-6 sm:pt-12">
        <p className="font-display text-4xl leading-tight sm:text-6xl">2027 마라톤 대회 찾기</p>
        <p role="status" className="mt-2 text-base sm:text-lg">대회를 불러오는 중입니다.</p>
      </div>
    </div>
  );
}

async function Races({ searchParams }: Pick<PageProps<"/">, "searchParams">) {
  const params = await searchParams;
  const data = await loadRaces().catch((error) => {
    console.error("대회 API 호출 실패:", error);
    return null;
  });

  if (!data) return <LoadError />;

  return (
    <RaceFinder
      races={data.races}
      meta={data.meta}
      today={todayInSeoul()}
      initial={parseFilters(params, data.meta.regions)}
      initialView={parseView(params)}
    />
  );
}
