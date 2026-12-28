"use client";

export function LoadError() {
  return (
    <main className="mx-auto max-w-xl px-5 py-24">
      <h1 className="font-display text-3xl">대회 정보를 불러오지 못했습니다</h1>
      <p className="mt-3 text-muted-foreground">대회 데이터 서버가 응답하지 않습니다. 잠시 뒤 다시 불러오세요.</p>
      <button
        type="button"
        onClick={() => window.location.reload()}
        className="mt-6 h-11 rounded-md bg-primary px-5 font-medium text-primary-foreground"
      >
        다시 불러오기
      </button>
    </main>
  );
}
