import { Suspense } from "react";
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

  if (!data) {
    return (
      <main className="mx-auto max-w-xl px-5 py-24">
        <h1 className="font-display text-3xl">대회 정보를 불러오지 못했습니다</h1>
        <p className="mt-3 text-muted-foreground">
          대회 데이터 서버가 응답하지 않습니다. 잠시 뒤 다시 불러오세요.
        </p>
        {/* 서버에 다시 요청해야 하므로 Link 대신 일반 이동을 씁니다 */}
        <form>
          <button className="mt-6 h-11 rounded-md bg-primary px-5 font-medium text-primary-foreground">
            다시 불러오기
          </button>
        </form>
      </main>
    );
  }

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
