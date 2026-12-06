"use client";
// 홈 시작(12/2 시안 H01 · H00): 공사 타일을 여러 개 고르고 '인테리어 진행하기' 단추 하나로 넘어가요.
// 12/4 멘토 피드백 1: '또는 말로' 입력 칸은 뺐어요(말로 적기는 고도화). 지역 · 거주 여부는 다음 화면 카드가 물어요.
// 누르면 고른 공사를 이 기기 답(mj_guest_v3)에 두고 재재 채팅(/start)으로 가요.
// 오른쪽 견본은 서버 계산 값 그대로예요(lib/api/guest.getSampleParts). 화면은 더하지 않고, 고른 공사 줄만 진하게 보여요.
import { useState } from "react";
import { useRouter } from "next/navigation";
import { Money } from "@/components/ui/Money";
import { START_INTRO_KEY, type TradeKey } from "@/components/start/intro";
import type { SampleParts } from "@/lib/api/guest";
import type { Region } from "@/lib/api/project";
import { supplyPyeongText, wonFull } from "@/lib/format";
import { EMPTY_DRAFT } from "@/lib/guest/info";
import { draftOf, readGuest, writeGuest } from "@/lib/guest/store";
import { tradeLabel } from "@/lib/labels";
import s from "./HomeStart.module.css";

const TILES: { key: TradeKey | null; name: string; sub: string }[] = [
  { key: "mokgong", name: "목공", sub: "몰딩 · 걸레받이 · 문" },
  { key: "floor", name: "마루", sub: "강마루" },
  { key: "dobae", name: "도배", sub: "실크 · 합지" },
  { key: null, name: "욕실 · 타일", sub: "준비 중" },
];
/** 견본 줄 이름(시안: '목공 - 몰딩 · 걸레받이') */
const SAMPLE_ROW: Record<TradeKey, string> = { mokgong: "목공 - 몰딩 · 걸레받이", floor: "마루 - 강마루", dobae: "도배 - 실크" };

export function HomeStart({ sample }: { regions: Region[]; today: string; sample: SampleParts | null }) {
  const router = useRouter();
  const [picked, setOn] = useState<TradeKey[]>([]);

  function toggle(k: TradeKey) { setOn((x) => (x.includes(k) ? x.filter((y) => y !== k) : [...x, k])); }

  function start() {
    const mok = picked.includes("mokgong");
    const flo = picked.includes("floor");
    // 이 기기에 적어 둔 답 위에 새로 고른 공사만 덮어요(아무것도 안 골랐으면 공사는 그대로)
    const saved = readGuest();
    const base = saved ? draftOf(saved) : EMPTY_DRAFT;
    const trades = picked.length ? { mok, flo, floor: flo ? (base.floor ?? "maru") : null, dobae: picked.includes("dobae") } : {};
    writeGuest({ ...base, ...trades });
    try { window.sessionStorage.setItem(START_INTRO_KEY, JSON.stringify({ trades: picked, say: "" })); } catch { /* 막혀도 노트에서 이어가요 */ }
    router.push("/start");
  }

  const parts = sample?.parts ?? [];
  const pyeong = parts[0]?.quote.pyeong;
  return (
    <div className={s.wrap}>
      <section className={s.left} aria-labelledby="home-t">
        <p className={s.eb}>인테리어가 처음이어도</p>
        <h1 id="home-t" className={s.h}>어떤 공사를 하세요?<br /><span className={s.blue}>재재가 끝까지 챙겨요</span></h1>
        <p className={s.lead}>여러 개 골라도 돼요 · 집 정보는 다음 화면에서 재재가 하나씩 물어요</p>
        <div className={s.tiles} role="group" aria-label="하고 싶은 공사">
          {TILES.map((t) => {
            const sel = !!t.key && picked.includes(t.key);
            return (
              <button key={t.name} type="button" className={`${s.tile} ${sel ? s.on : ""}`} disabled={!t.key} aria-pressed={t.key ? sel : undefined}
                onClick={() => t.key && toggle(t.key)}>
                <span className={s.bx} aria-hidden="true">✓</span>
                <b>{t.name}</b>
                <small>{t.sub}</small>
              </button>
            );
          })}
        </div>
        <button type="button" className={s.go} disabled={!picked.length} onClick={start}>{picked.length ? `인테리어 진행하기 · ${picked.length}개` : "공사를 하나 이상 골라 주세요"}</button>
        <p className={s.trust}><span>가입 없이 1분</span>{parts[0]?.quote.quotes != null ? <span>업체 견적 {parts[0].quote.quotes}건 시장 단가</span> : null}<span>연락처는 동의할 때만</span></p>
      </section>
      <div className={s.right}>
        {sample && parts.length ? (
          <section className={s.sample} aria-labelledby="home-sample">
            <small id="home-sample">이렇게 나와요 · 시장견적서 견본</small>
            <p className={s.cond}>{pyeong ? `${supplyPyeongText(pyeong)} · ` : ""}{parts.map((p) => tradeLabel(p.trade)).join(" · ")}</p>
            <Money value={sample.total} size="big" className={s.big} />
            <ul className={s.rows}>
              {parts.map((p) => (
                <li key={p.trade} className={picked.length && !picked.includes(p.trade) ? s.dim : undefined}>
                  <span>{SAMPLE_ROW[p.trade]}</span><b className="mj-num">{wonFull(p.quote.total)}</b>
                </li>
              ))}
            </ul>
            <p className={s.s1}>업체 견적이 아니라 믿집 참고 금액이에요 · 부가세 포함</p>
          </section>
        ) : null}
        <ol className={s.how} aria-label="이렇게 진행돼요">
          <li><i>1</i><b>시장견적서</b><small>1분</small></li>
          <li><i>2</i><b>공사별 업체 3곳 비교</b></li>
          <li><i>3</i><b>실측 · 일정은 재재가</b></li>
        </ol>
      </div>
    </div>
  );
}
