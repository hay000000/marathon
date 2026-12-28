import { BadgeCheck, ExternalLink } from "lucide-react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Suspense, type ReactNode } from "react";
import { BackLink } from "@/components/races/back-link";
import { DateLanes } from "@/components/races/date-lanes";
import { LoadError } from "@/components/races/load-error";
import { Registration } from "@/components/races/race-list";
import { loadRace } from "@/lib/api";
import { fullDate, linkKind, placeOf, safeLink, shortDate, todayInSeoul, type Race } from "@/lib/races";

type Props = PageProps<"/races/[id]">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const race = await loadRace((await params).id).catch(() => null);
  if (!race) return { title: "2027 마라톤 대회 찾기" };
  return {
    title: `${race.name} | 2027 마라톤 대회 찾기`,
    description: `${fullDate(race)}, ${placeOf(race)}. 접수 기간과 종목을 확인하세요.`,
  };
}

export default function Page({ params }: Props) {
  return (
    <Suspense fallback={<Loading />}>
      <Detail params={params} />
    </Suspense>
  );
}

function Loading() {
  return (
    <div className="min-h-80 bg-track text-white">
      <p role="status" className="mx-auto max-w-5xl px-4 pt-20 sm:px-6">대회 정보를 불러오는 중입니다.</p>
    </div>
  );
}

const LINK = {
  official: { label: "공식 사이트 열기", help: "참가 신청과 최신 공지는 공식 사이트에서 확인하세요." },
  verified: { label: "날짜를 확인한 페이지 열기", help: "대회 날짜를 확인한 페이지입니다. 접수 방법도 여기에서 찾아보세요." },
  listing: { label: "대회 소개 페이지 열기", help: "공식 사이트가 없거나 열리지 않아 일정 모음 사이트로 연결합니다." },
};

async function Detail({ params }: Pick<Props, "params">) {
  const { id } = await params;
  let race: Race | null;
  try {
    race = await loadRace(id);
  } catch (error) {
    console.error("대회 API 호출 실패:", error);
    return <LoadError />;
  }
  if (!race) notFound();

  const today = todayInSeoul();
  const link = safeLink(race.link_url);
  const { start, end } = race.registration;

  return (
    <>
      <header className="bg-track text-white">
        <div className="mx-auto max-w-5xl px-4 pt-4 sm:px-6 sm:pt-6">
          <BackLink />
          <h1 className="mt-4 font-display text-3xl leading-tight text-balance sm:mt-6 sm:text-5xl">{race.name}</h1>
          <p className="mt-3 mb-7 text-base sm:text-lg">
            {fullDate(race)}
            {race.start_time && `, ${race.start_time} 출발`}
          </p>
          <DateLanes race={race} today={today} />
        </div>
      </header>

      <main className="mx-auto grid max-w-5xl gap-x-16 gap-y-10 px-4 py-10 sm:px-6 md:grid-cols-[minmax(0,1fr)_18rem]">
        {/* 휴대폰에서는 접수 상태와 링크가 먼저 보입니다 */}
        <section aria-label="접수" className="md:order-last">
          <Registration race={race} today={today} />
          {link && (
            <>
              <a
                href={link}
                target="_blank"
                rel="noopener noreferrer"
                className="mt-4 flex min-h-12 items-center justify-center gap-2 rounded-md bg-primary px-4 py-2 font-bold text-primary-foreground hover:bg-primary/85"
              >
                {LINK[linkKind(race)].label}
                <ExternalLink aria-hidden className="size-4 shrink-0" />
                <span className="sr-only">(새 창)</span>
              </a>
              <p className="mt-2 text-sm text-muted-foreground">{LINK[linkKind(race)].help}</p>
            </>
          )}
        </section>

        <div>
          <dl className="divide-y border-y">
            <Row title="장소">{placeOf(race)}</Row>
            <Row title="종목">
              {race.courses.length > 0 ? (
                <ul className="flex flex-wrap gap-1.5">
                  {race.courses.map((c, i) => <li key={i} className="rounded-sm bg-secondary px-2.5 py-1 font-medium">{c}</li>)}
                </ul>
              ) : "종목 미공표"}
            </Row>
            <Row title="접수 기간">
              {start || end
                ? `${start ? shortDate(start) : "시작일 미공표"}부터 ${end ? `${shortDate(end)}까지` : "(마감일 미공표)"}`
                : "아직 확인된 접수 일정이 없습니다"}
            </Row>
            {race.major && <Row title="구분">세계 메이저 마라톤</Row>}
            {race.note && <Row title="참고">{race.note}</Row>}
          </dl>
          {race.verified ? (
            <p className="mt-5 flex gap-2 text-[15px]">
              <BadgeCheck aria-hidden className="mt-0.5 size-5 shrink-0 text-saturday" />
              공식 사이트에서 대회 날짜를 직접 확인했습니다.
            </p>
          ) : (
            <p className="mt-5 text-[15px] text-muted-foreground">
              일정 모음 사이트에서 모은 정보라 실제와 다를 수 있습니다. 신청하기 전에 공식 공지에서 날짜와 장소를 확인하세요.
            </p>
          )}
        </div>
      </main>
    </>
  );
}

function Row({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="grid gap-1 py-4 sm:grid-cols-[7rem_minmax(0,1fr)]">
      <dt className="text-[15px] text-muted-foreground">{title}</dt>
      <dd>{children}</dd>
    </div>
  );
}
