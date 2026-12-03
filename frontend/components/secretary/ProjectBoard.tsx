"use client";
// 오른쪽 '진행' 패널(12/3 개선판, docs/design/right-panel-final-1203): 단계 타임라인 + 끝난 단계 한 줄 접기 + 날짜 단계는 작은 막대.
// 위에서: 끝난 단계 n개(접힘) → 지금 할 일 카드(공정 줄) → 다음 · 남은 단계 → 금액 · 기간 칸 → 우리 집 · 링크.
// 검은 상자는 쓰지 않아요(12/3 성민 피드백). 고르기 · 요청 · 확정은 대화 맨 아래 카드에서 하고, 카드 단추는 그 카드로 데려가요.
// '지금'은 가장 늦은 공정의 단계예요. 금액 · 날짜는 서버 값 그대로예요.
import { useState, type ReactNode } from "react";
import { dateShort, won } from "@/lib/format";
import { NOW_TASK } from "./Plan";
import s from "./board.module.css";

export type BoardVendor = { trade: string; label: string; name: string; state: string; picked?: number };
export type BoardTrade = { trade: string; label: string; now: number; start?: string | null; end?: string | null };

/** 공정 카드 '다음:' 글. 업체 단계에서 이미 담았으면 실측 날짜가 다음이에요 */
export function nextTask(now: number, picked = 0): string {
  if (now >= 8) return "공사 끝";
  if (now === 2 && picked > 0) return "실측 날짜 고르기";
  return NOW_TASK[now]?.[0] ?? "";
}

/** 패널 단계 이름(플랜 8칸과 같은 순서) */
const STEP_NAME = ["우리 집 정보", "시장견적서", "업체 담기", "실측 날짜", "견적서 · 업체 확정", "공사 날짜", "공사", "끝 확인 · 리뷰"] as const;
/** '다음' 줄 아래 한 줄: 그 단계에서 무엇이 일어나는지 */
const NEXT_HINT: Record<number, string> = {
  2: "공정마다 3곳까지 담아 실측을 받아요",
  3: "업체가 날짜를 내면 하루에 몰 수 있어요",
  4: "업체가 실측 견적서를 보내면 실측이 끝나요",
  5: "업체 날짜를 한 축에 놓고 겹침을 봐요",
  6: "공사 전: 관리사무소 신고 · 엘리베이터 보양",
  7: "업체가 최종견적서를 보내요",
};
/** 공정마다 담을 수 있는 업체 수(서버 SLOTS) */
const SLOTS = 3;

export function ProjectBoard({ open, facts, onHome, std, onStd, vendors, onVendors, trades, active, onTrade, onStep, period, onPlan, onDocs, onLog, picker }: {
  open: boolean;
  facts: string[];
  onHome: () => void;
  std: number | null;
  onStd: () => void;
  vendors: BoardVendor[];
  onVendors: () => void;
  trades: BoardTrade[];
  active: string;
  onTrade: (t: string) => void;
  /** 단계 · 공정을 주면 대화 맨 아래 카드를 그 단계로 */
  onStep: (step: number, trade?: string) => void;
  period: { start: string; end: string; days: number; final: boolean } | null;
  onPlan: () => void;
  onDocs: () => void;
  onLog: () => void;
  /** 업체 단계면 패널 안에서 바로 담기(멘토 11/30 #13: 업체 고르기는 오른쪽 패널에서) */
  picker?: ReactNode;
}) {
  const [past, setPast] = useState(false);
  const pickedOf = (t: string) => vendors.find((y) => y.trade === t)?.picked ?? 0;
  const live = trades.filter((x) => x.now < 8);
  const step = live.length ? Math.min(...live.map((x) => x.now)) : 8;
  /** 지금 단계에 있는 공정(카드 단추는 이 공정의 대화 카드로) */
  const lead = live.find((x) => x.now === step) ?? null;
  // 업체 단계에서 지금 단계 공정이 모두 담았으면 실측 날짜 고르기가 지금 할 일이에요(공정 카드 '다음:' 글과 같은 말)
  const toVisit = step === 2 && live.filter((x) => x.now === 2).every((x) => pickedOf(x.trade) > 0);
  const task: readonly [string, string] | null = step >= 8 ? null : toVisit ? ["실측 날짜 고르기", "담은 업체 날짜를 한 표에서 골라요"] : NOW_TASK[step] ?? null;
  const done = Math.min(step, STEP_NAME.length);
  // 날짜 막대: 공사 날짜 단계부터 서버가 준 공정별 시작 · 끝 날짜를 한 축에 놓아요
  const ds = trades.flatMap((x) => (x.start && x.end ? [x.start, x.end] : [])).sort();
  const lo = ds[0] ? Date.parse(ds[0]) : 0;
  const span = ds.length ? Math.max(Date.parse(ds[ds.length - 1]) - lo, 1) : 1;
  const pos = (x: BoardTrade) => (x.start && x.end ? { left: `${((Date.parse(x.start) - lo) / span) * 100}%`, width: `${Math.max(((Date.parse(x.end) - Date.parse(x.start)) / span) * 100, 6)}%` } : null);
  const dated = step >= 5 && ds.length > 0;

  const row = (x: BoardTrade) => {
    const v = vendors.find((y) => y.trade === x.trade);
    const picked = v?.picked ?? 0;
    const slots = x.now === 2 && step === 2;
    const right = x.now >= 8 ? "끝" : x.now > step ? `앞서 감 · ${v?.state ?? ""}` : slots ? (picked >= SLOTS ? "다 담음" : `${SLOTS - picked}곳 더`) : (v?.state ?? "");
    const p = dated ? pos(x) : null;
    const on = x.trade === active;
    return (
      <li key={x.trade}>
        <button type="button" className={on ? `${s.row} ${s.rowOn}` : s.row} onClick={() => onTrade(x.trade)} aria-pressed={on}>
          <b>{x.label}</b>
          {dated ? (
            <span className={s.lane}>
              <span className={s.track} aria-hidden="true">{p ? <i className={x.now >= 7 ? s.laneDone : undefined} style={p} /> : null}</span>
              <small className="mj-num">{x.start && x.end ? `${dateShort(x.start)}~${dateShort(x.end)}` : "날짜 전"}</small>
            </span>
          ) : (
            <span className={s.who}>
              {slots ? <span className={s.slot} aria-label={`${SLOTS}곳 중 ${picked}곳 담음`}>{Array.from({ length: SLOTS }, (_, i) => <i key={i} className={i < picked ? s.slotOn : undefined} />)}</span> : null}
              <span>{v?.name ?? "아직 안 담음"}</span>
            </span>
          )}
          <em className={x.now >= 8 ? s.ok : x.now > step ? s.ahead : undefined}>{right}</em>
        </button>
      </li>
    );
  };

  return (
    <aside id="jj-board" className={open ? `${s.board} ${s.open}` : s.board} aria-labelledby="jj-board-t">
      <div className={s.head2}><h2 id="jj-board-t" className={s.title}>진행</h2><small>재재가 들고 있어요 · {trades.map((x) => x.label).join(" → ")}</small></div>

      {done > 0 ? (
        <div className={s.past}>
          <button type="button" className={s.pastBtn} aria-expanded={past} aria-controls="jj-past" onClick={() => setPast((x) => !x)}>
            <span className={s.ck} aria-hidden="true">✓</span>
            <span><b>끝난 단계 <span className="mj-num">{done}개</span></b><small>마지막 · {STEP_NAME[done - 1]}</small></span>
            <em>{past ? "접기" : "펼치기"}</em>
          </button>
          {past ? (
            <ol id="jj-past" className={s.pastList}>
              {STEP_NAME.slice(0, done).map((n, i) => (
                <li key={n}><button type="button" onClick={() => onStep(i, lead?.trade)}><span className={s.ck} aria-hidden="true">✓</span>{n}<i aria-hidden="true">›</i></button></li>
              ))}
            </ol>
          ) : null}
        </div>
      ) : null}

      {task ? (
        <section className={s.card} aria-labelledby="jj-now-t">
          <small>지금 할 일{lead && live.length > 1 ? ` · ${lead.label}부터` : ""}</small>
          <h3 id="jj-now-t">{task[0]}</h3>
          <p>{task[1]}</p>
          <ul className={s.rows}>{trades.map(row)}</ul>
          {picker}
          <button type="button" className={s.go} onClick={() => onStep(toVisit ? 3 : step, lead?.trade)}>{picker ? "업체 모두 보기 · 정렬 · 필터 ›" : "대화 카드에서 하기 ›"}</button>
        </section>
      ) : (
        <section className={s.card} aria-labelledby="jj-now-t">
          <p className={s.ban}>✓ 공사가 모두 끝났어요</p>
          <h3 id="jj-now-t">최종견적서 · 리뷰</h3>
          <ul className={s.rows}>{trades.map(row)}</ul>
          <button type="button" className={s.go} onClick={onDocs}>서류 보기 ›</button>
        </section>
      )}

      {step < 7 ? (
        <div className={s.nx}>
          <span className={s.ring} aria-hidden="true" />
          <p><b>다음 · {STEP_NAME[step + 1]}</b>{NEXT_HINT[step + 1] ? <small>{NEXT_HINT[step + 1]}</small> : null}</p>
        </div>
      ) : null}
      {step < 6 ? <p className={s.rest}>남은 단계 <span className="mj-num">{STEP_NAME.length - step - 2}개</span> · {STEP_NAME.slice(step + 2).join(" → ")}</p> : null}

      <div className={s.foot}>
        <button type="button" onClick={onStd}><small>시장견적서</small><b className="mj-num">{std != null ? won(std) : "—"}</b></button>
        <button type="button" onClick={onPlan}><small>{period?.final ? "공사" : "예상 공사"}</small><b className="mj-num">{period ? `${dateShort(period.start)}~${dateShort(period.end)}` : "—"}</b></button>
      </div>
      <button type="button" className={s.home} onClick={onHome}><small>우리 집</small><span>{facts.join(" · ")}</span><i aria-hidden="true">›</i></button>
      <div className={s.links}>
        <button type="button" className={s.more} onClick={onDocs}>서류 보기 ›</button>
        <button type="button" className={s.more} onClick={onVendors}>업체 모두 보기 ›</button>
        <button type="button" className={s.more} onClick={onLog}>결정 기록 ›</button>
      </div>
    </aside>
  );
}
