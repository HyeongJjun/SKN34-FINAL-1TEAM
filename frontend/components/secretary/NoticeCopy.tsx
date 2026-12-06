"use client";

// 공사 전 관리사무소 · 이웃에 보낼 안내 문장(정해 둔 글). 날짜는 서버가 준 공정별 시작 · 끝 그대로예요
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { dateShort } from "@/lib/format";
import s from "./NoticeCopy.module.css";

export type NoticeTrade = { word: string; start: string; end: string; vendor: string };

const NOISY = new Set(["목공", "마루", "타일"]);

export function noticeLines(trades: NoticeTrade[]): { office: string[]; neighbor: string[] } {
  const span = (t: NoticeTrade) => `${t.word} ${dateShort(t.start)} ~ ${dateShort(t.end)}`;
  const noisy = trades.filter((t) => NOISY.has(t.word));
  return {
    office: [
      "안녕하세요, [동 · 호수]입니다. 인테리어 공사 일정을 알려 드려요.",
      ...trades.map((t) => `${span(t)} (${t.vendor})`),
      "엘리베이터 보양과 공사 신고서가 필요하면 알려 주세요.",
    ],
    neighbor: [
      "안녕하세요, [동 · 호수]입니다. 아래 날짜에 인테리어 공사가 있어요.",
      ...trades.map(span),
      ...(noisy.length ? [`소음은 주로 ${noisy.map((t) => t.word).join(" · ")} 하는 날에 나요. 불편을 드려 죄송해요.`] : ["불편을 드려 죄송해요."]),
    ],
  };
}

function Block({ title, lines }: { title: string; lines: string[] }) {
  const [done, setDone] = useState<boolean | null>(null);
  async function copy() {
    try { await navigator.clipboard.writeText(lines.join("\n")); setDone(true); } catch { setDone(false); }
  }
  return (
    <section className={s.box} aria-label={title}>
      <p className={s.title}>{title}</p>
      {lines.map((t) => <p key={t}>{t}</p>)}
      <Button variant="weak" size="sm" onClick={() => void copy()}>{done ? "복사했어요" : "문장 복사"}</Button>
      {done === false ? <p className={s.fail} role="status">복사하지 못했어요. 글을 길게 눌러 복사해 주세요.</p> : null}
    </section>
  );
}

export function NoticeCopy({ trades }: { trades: NoticeTrade[] }) {
  if (!trades.length) return null;
  const x = noticeLines(trades);
  return (
    <div className={s.wrap}>
      <Block title="관리사무소에 보낼 문장" lines={x.office} />
      <Block title="이웃에 붙일 문장" lines={x.neighbor} />
      <p className={s.note}>[동 · 호수]는 붙여 넣은 뒤 바꿔 주세요.</p>
    </div>
  );
}
