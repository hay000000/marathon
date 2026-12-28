import type { Metadata } from "next";
import { Black_Han_Sans, IBM_Plex_Sans_KR } from "next/font/google";
import "./globals.css";

const body = IBM_Plex_Sans_KR({ variable: "--font-body", weight: ["400", "500", "700"], preload: false });
const display = Black_Han_Sans({ variable: "--font-display", weight: "400", preload: false });

export const metadata: Metadata = {
  title: "2027 마라톤 대회 찾기",
  description: "2027년 국내외 마라톤 대회를 월, 종목, 지역, 접수 상태로 찾습니다.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="ko" className={`${body.variable} ${display.variable} antialiased`}>
      <body>{children}</body>
    </html>
  );
}
