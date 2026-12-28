"use client";

import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect } from "react";

// 이 탭에서 대회 찾기 화면을 거쳐 왔는지. 새로고침하거나 링크로 바로 들어오면 false입니다.
let cameFromFinder = false;

export function useMarkFinder() {
  useEffect(() => {
    cameFromFinder = true;
  }, []);
}

/** 목록에서 왔으면 뒤로 가서 보던 조건과 위치를 지키고, 아니면 첫 화면으로 갑니다. */
export function BackLink() {
  const router = useRouter();
  return (
    <Link
      href="/"
      onClick={(e) => {
        if (!cameFromFinder || e.metaKey || e.ctrlKey || e.shiftKey) return;
        e.preventDefault();
        router.back();
      }}
      className="inline-flex h-11 items-center gap-2 text-[15px] underline-offset-4 hover:underline focus-visible:outline-white!"
    >
      <ArrowLeft aria-hidden className="size-4" />
      대회 찾기로 돌아가기
    </Link>
  );
}
