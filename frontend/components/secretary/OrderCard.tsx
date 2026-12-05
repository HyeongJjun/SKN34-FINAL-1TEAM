// 가입 뒤 첫 카드(12/2 시안 08 · 12/4 멘토 피드백 5): 예정 공정표 막대 + 왜 그 순서인지 한 줄씩. 일 칸은 서버 예상 공정표(plan.days)의 n번째 공사일, 금액은 서버 overview.money 공정별 시장견적서 그대로
import { Fragment } from "react";
import type { ApiPlan } from "@/lib/api/project";
import { wonFull } from "@/lib/format";
import { tradeLabel } from "@/lib/labels";
import s from "./OrderCard.module.css";

const WHY: Record<string, string> = { mokgong: "먼지 나는 일 먼저", tile: "물 쓰는 일은 마루 전에", floor: "다른 공사와 안 겹치게", dobae: "마무리" };
/** 왜 그 순서인지(초안, 공정 담당 확인 필요) */
const WHY_LONG: Record<string, string> = {
  mokgong: "자르고 박는 일이라 먼지가 많아요. 마감재가 들어오기 전에 끝내요.",
  tile: "물을 쓰는 일이라 바닥 · 벽지보다 먼저 해요.",
  floor: "바닥을 까는 동안은 다른 공사가 못 들어가서 따로 잡아요.",
  dobae: "벽지는 먼지 · 긁힘에 약해서 맨 마지막에 발라요.",
};
const TONE: Record<string, string> = { mokgong: s.mok, tile: s.tile, floor: s.floor, dobae: s.dobae };

export function OrderCard({ plan, trades, std, onStd, who }: { plan: ApiPlan | null; trades: string[]; std: (t: string) => number | null; onStd?: () => void; /** 확정한 업체 이름(확정 뒤 공정표) */ who?: (t: string) => string | null }) {
  // 공사하는 날만 순서대로 1, 2, 3 … (쉬는 날은 빼요)
  const work = (plan?.days ?? []).filter((d) => d.trade);
  const dayNo = [...new Set(work.map((d) => d.day))];
  const n = dayNo.length;
  const rows = trades.map((t) => {
    const mine = work.filter((d) => d.trade === t).map((d) => dayNo.indexOf(d.day));
    return { t, from: mine.length ? Math.min(...mine) : -1, to: mine.length ? Math.max(...mine) : -1, days: new Set(mine).size };
  });
  return (
    <div className={s.card}>
      <p className={s.head}><b>{who ? "공정표 · 업체 확정" : "예정 공정표"}</b><small>{n ? <>예상 공사 기간 <b className="mj-num">{n}일</b> · 쉬는 날 빼고 · </> : null}{who ? "확정 금액" : "시장견적서 기준"} · 부가세 포함</small></p>
      <div className={s.grid} style={{ ["--n" as string]: Math.max(n, 1) }} role="table" aria-label="공사 순서와 공사 날짜 순서">
        <div className={s.row} role="row">
          <span role="columnheader"><span className="mj-sr">공사</span></span>
          <span className={s.axis} role="columnheader">{dayNo.map((_, i) => <i key={i}>{i + 1}</i>)}</span>
          <span role="columnheader" className={s.amt}>금액</span>
        </div>
        {rows.map((r, i) => {
          const v = std(r.t);
          return (
            <Fragment key={r.t}>
            <div className={s.row} role="row">
              <span role="cell" className={s.name}><b>{i + 1} {tradeLabel(r.t)}{r.days ? ` · ${r.days}일` : ""}</b><small>{who?.(r.t) ?? WHY[r.t] ?? ""}</small></span>
              <span role="cell" className={s.axis}>
                {r.from >= 0 ? <em className={`${s.bar} ${TONE[r.t] ?? ""}`} style={{ gridColumn: `${r.from + 1} / ${r.to + 2}` }} aria-label={`${r.from + 1}일째부터 ${r.to + 1}일째까지`} /> : <small className={s.none}>날짜 계산 전</small>}
              </span>
              <span role="cell" className={`${s.amt} mj-num`}>{v != null ? wonFull(v) : "—"}</span>
            </div>
            {!who && WHY_LONG[r.t] ? <p className={s.why}>{WHY_LONG[r.t]}</p> : null}
            </Fragment>
          );
        })}
      </div>
      <p className={s.foot}>
        <span>일 = 공사 날짜 순서 · 실제 날짜는 업체와 맞춰요</span>
        {onStd ? <button type="button" className={s.link} onClick={onStd}>줄별 내역 · 근거 ›</button> : null}
      </p>
    </div>
  );
}
