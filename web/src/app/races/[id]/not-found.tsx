import Link from "next/link";

export default function NotFound() {
  return (
    <main className="mx-auto max-w-xl px-5 py-24">
      <h1 className="font-display text-3xl">없는 대회입니다</h1>
      <p className="mt-3 text-muted-foreground">주소가 잘못됐거나 목록에서 빠진 대회입니다.</p>
      <Link href="/" className="mt-6 inline-flex h-11 items-center rounded-md bg-primary px-5 font-medium text-primary-foreground">
        대회 찾기로 가기
      </Link>
    </main>
  );
}
