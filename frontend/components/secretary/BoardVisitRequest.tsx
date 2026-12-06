"use client";
// 재재 보드 '실측' 칸에서 바로 실측 요청(2026-11-26 사용자: 요청 화면이 할 게 많고 불편해서 재재 화면 안으로).
// 공정(도배 · 목공)마다 따로 보내요(2026-11-26 팀 피드백 5: 목공을 담아도 도배만 요청되던 것).
// 담은 업체마다 그 업체가 등록한 영업일에서 반나절 하나를 고르면 그 업체에 보내요(안 고른 업체는 이번에 안 보내요).
// POST /projects/{id}/visits {trade, vendor_ids, picks}: 서버가 영업일 · 빈 반나절 · 한 집 같은 반나절(409)을 다시 봐요.
// 업체마다 달력 대신 한 장의 주간 표(업체 줄 × 날짜 칸)에서 골라요(12/1 B안 시안).
// 현장 정보 칸은 뺐어요(12/3 성민 피드백). 주차 · 엘리베이터 · 사진은 요청 뒤 업체 채팅으로 주고받아요.
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import type { DayPick } from "@/components/visit/OpenDayPicker";
import type { VisitDraft } from "@/lib/api/visit";
import { call, type Schemas } from "@/lib/backend/client";
import { dateShort, won } from "@/lib/format";
import { batchFailText, batchOutcome, requestButton, requestSaid, sendable, stuckWhy, visitRowKey } from "./boardLink";
import { WeekPick } from "./WeekPick";
import { sendTimes, timeWord } from "@/components/visit/TimePop";
import s from "./flow.module.css";

type Created = Schemas["VisitCreateOut"];
type Act = (key: string, fn: () => Promise<unknown>, said?: string | ((out: unknown) => string | null)) => Promise<boolean>;

/** 보낸 뒤 부르는 것: 만들어진 요청(업체 채팅 열기용) */
type OnSent = (sent: { visitId: string; vendorName: string }[]) => void;
/** 일부가 안 됐을 때의 안내를 부모에 넘겨요(#321 재리뷰 1): 요청 표가 화면에서 빠져도 남게. null이면 지움 */
type OnFail = (text: string | null) => void;

export function BoardVisitRequest({ pid, trade, draft, stuck = [], today, busy, act, onSent, onFail }: { pid: string; trade: "dobae" | "mokgong" | "floor" | "tile"; draft: VisitDraft; stuck?: { vendor_id: string; state?: string | null }[]; today: string; busy: string | null; act: Act; onSent?: OnSent; onFail?: OnFail }) {
  const word = trade === "dobae" ? "도배" : trade === "floor" ? "마루" : trade === "tile" ? "타일" : "목공";
  const [days, setDays] = useState<Record<string, DayPick | null>>({});
  const [failed, setFailed] = useState<string | null>(null);
  // 담았지만 지금 요청할 수 없는 업체(안 해요 · 가견적 준비 중 · 두 번 답 없음)는 날짜 대신 까닭을 보이고 보내지 않아요(#291 리뷰)
  const why = new Map(stuck.map((v) => [v.vendor_id, stuckWhy(v.state, trade)]));
  const open = sendable(draft.vendors, stuck);
  const picks = open.flatMap((v) => (days[v.vendor_id] ? [{ vendor_id: v.vendor_id, name: v.name, ...days[v.vendor_id]! }] : []));
  // 같은 반나절에 업체 둘은 안 돼요(서버도 409). 보내기 전에 먼저 알려요
  const halves = picks.map((x) => `${x.day}-${x.half}`);
  const clash = new Set(halves).size !== halves.length;
  const lines = picks.map((x) => ({ vendor_id: x.vendor_id, text: `${x.name} ${dateShort(x.day)}${x.time ? ` ${timeWord(x.time)}` : ""}` }));
  // 요청할 수 있는 업체가 없으면 날짜 칸이 없으니 단추 대신 안내(#292)
  const btn = requestButton(open.length, picks.length, word);
  const send = () => act(`visit-req-${trade}`, async () => {
    setFailed(null);
    onFail?.(null);
    const out = await call<Created>("POST", `/projects/${pid}/visits`, { trade, vendor_ids: picks.map((x) => x.vendor_id), picks: picks.map(({ vendor_id, day, half }) => ({ vendor_id, day, half })) });
    if (out.failed.length) { const text = `${word} ${out.failed.length}곳에는 보내지 못했어요. 업체 칸에서 다시 확인해 주세요.`; if (onFail) onFail(text); else setFailed(text); }
    await sendTimes(pid, out.created.flatMap((c) => { const x = picks.find((p) => p.vendor_id === c.vendor_id); return x ? [{ visit_id: c.id, day: x.day, time: x.time }] : []; }));
    onSent?.(out.created.flatMap((c) => { const x = picks.find((p) => p.vendor_id === c.vendor_id); return x ? [{ visitId: c.id, vendorName: x.name }] : []; }));
    return out;
  }, (out) => { const line = requestSaid(lines, (out as Created).created); return line ? `${word} ${line}` : null; });
  // 12/4: 공사 날짜 표와 같은 모양(머리에 칩 · 제목 · 고른 수 · 보내기 단추)
  const action = btn.show ? <Button size="sm" disabled={!picks.length || clash} busy={busy === `visit-req-${trade}`} onClick={() => void send()}>{btn.label}</Button> : null;
  return (
    <div className={s.card}>
      {open.length ? <WeekPick pid={pid} today={today} value={days} head={{ step: "일정 1/2", title: `${word} 실측 요청 · 날짜 고르기`, action }}
        vendors={open.map((v) => ({ vendor_id: v.vendor_id, name: v.name, sub: v.estimate_total != null ? `${word} · 가견적 ${won(v.estimate_total)}` : word }))}
        onChange={(id, x) => setDays((d) => ({ ...d, [id]: x }))} /> : null}
      <p className={s.note}>업체 줄마다 &apos;가능&apos;을 눌러 날짜와 시각을 고르면 그 업체에 보내요. 시각은 업체 채팅으로 함께 가고, 업체가 수락하면 확정돼요.</p>
      {draft.vendors.filter((v) => why.has(v.vendor_id)).map((v) => (
        <p key={v.vendor_id} className={s.note}><b>{v.name}</b> · {why.get(v.vendor_id)} · 지금은 실측을 요청할 수 없어요. 업체 칸에서 빼 주세요.</p>
      ))}
      {clash ? <p className="mj-error" role="alert">그날은 다른 업체로 다 찼어요. 다른 날이나 시각을 골라 주세요.</p> : null}
      {failed ? <p className="mj-error" role="alert">{failed}</p> : null}
      {btn.show ? null : <p className={s.note} role="status">{btn.note}</p>}
    </div>
  );
}

type Group = { trade: "dobae" | "mokgong" | "floor" | "tile"; word: string; draft: VisitDraft; stuck: { vendor_id: string; state?: string | null }[] };

/** 실측 날짜 한 번에 맞추기(12/1 B안 시안 d126): 공정 여럿의 담은 업체를 한 표(업체 줄 × 날짜 칸)에 모아 고르고,
 *  한 번 누르면 공정마다 POST /projects/{id}/visits로 보내요. 같은 반나절 두 곳은 '시간 겹침'(서버도 409) */
export function AllVisitRequest({ pid, groups, today, busy, act, onSent, onFail }: { pid: string; groups: Group[]; today: string; busy: string | null; act: Act; onSent?: OnSent; onFail?: OnFail }) {
  // 줄 식별자는 공정 + 업체(#321 리뷰 1): 같은 업체를 두 공정에 담아도 공정마다 날짜를 따로 골라요
  const [days, setDays] = useState<Record<string, DayPick | null>>({});
  const [failed, setFailed] = useState<string | null>(null);
  const rows = groups.flatMap((g) => sendable(g.draft.vendors, g.stuck).map((v) => ({ ...v, trade: g.trade, word: g.word, key: visitRowKey(g.trade, v.vendor_id) })));
  const stuck = groups.flatMap((g) => g.draft.vendors.filter((v) => g.stuck.some((x) => x.vendor_id === v.vendor_id)).map((v) => ({ v, why: stuckWhy(g.stuck.find((x) => x.vendor_id === v.vendor_id)?.state, g.trade), word: g.word })));
  const picks = rows.flatMap((v) => (days[v.key] ? [{ ...v, ...days[v.key]! }] : []));
  const halves = picks.map((x) => `${x.day}-${x.half}`);
  const clash = new Set(halves).size !== halves.length;
  if (!rows.length) return <p className={s.note} role="status">지금 실측을 요청할 수 있는 업체가 없어요. 업체 단계에서 '실측 요청'을 눌러 주세요.</p>;
  // 묶음 API(/visits/batch): 공정 하나가 안 돼도 다른 공정은 그대로 보내요(#321 리뷰 2). 된 요청은 시각 메시지까지 보내고,
  // 안 된 공정은 까닭을 보여요. 일부만 됐어도 던지지 않아서 act가 화면을 서버 상태로 다시 불러와요
  const send = () => act("visit-req-all", async () => {
    setFailed(null);
    onFail?.(null);
    const items = groups.flatMap((g) => {
      const mine = picks.filter((x) => x.trade === g.trade);
      return mine.length ? [{ trade: g.trade, vendor_ids: mine.map((x) => x.vendor_id), picks: mine.map(({ vendor_id, day, half }) => ({ vendor_id, day, half })) }] : [];
    });
    const out = await call<Schemas["VisitBatchOut"]>("POST", `/projects/${pid}/visits/batch`, { items });
    const { done, errors, lost } = batchOutcome(out.rows, picks);
    // 성공한 공정이 목록에서 빠지면 이 표가 사라져서, 안내는 부모가 들고 있어요(#321 재리뷰 1)
    const bad = batchFailText(errors, lost, (t) => groups.find((g) => g.trade === t)?.word ?? "");
    if (bad) { if (onFail) onFail(bad); else setFailed(bad); }
    await sendTimes(pid, done.map(({ visit, pick }) => ({ visit_id: visit.id, day: pick.day, time: pick.time })));
    onSent?.(done.map(({ visit, pick }) => ({ visitId: visit.id, vendorName: pick.name })));
    return done.map(({ pick }) => `${pick.word} ${pick.name} ${dateShort(pick.day)}${pick.time ? ` ${timeWord(pick.time)}` : ""}`);
  }, (out) => { const sent = out as string[]; return sent.length ? `실측을 요청했어요 · ${sent.join(" · ")}` : null; });
  const action = <Button size="sm" disabled={!picks.length || clash} busy={busy === "visit-req-all"} onClick={() => void send()}>{picks.length ? `${picks.length}곳에 실측 요청 보내기` : "날짜를 골라 주세요"}</Button>;
  return (
    <div className={s.card}>
      <WeekPick pid={pid} today={today} value={days} head={{ step: "일정 1/2", title: "실측 요청 · 날짜 고르기", action }}
        vendors={rows.map((v) => ({ key: v.key, vendor_id: v.vendor_id, name: v.name, sub: v.estimate_total != null ? `${v.word} · 가견적 ${won(v.estimate_total)}` : v.word }))}
        onChange={(key, x) => setDays((d) => ({ ...d, [key]: x }))} />
      <p className={s.note}>고른 업체 {rows.length}곳을 한 표에 모았어요. 업체 줄마다 &apos;가능&apos;을 눌러 날짜와 시각을 고르면 그 업체에 보내요. 시각은 업체 채팅으로 함께 가고, 업체가 수락하면 확정돼요.</p>
      {stuck.map(({ v, why, word }) => <p key={v.vendor_id} className={s.note}><b>{v.name}</b>({word}) · {why} · 지금은 실측을 요청할 수 없어요.</p>)}
      {clash ? <p className="mj-error" role="alert">그날은 다른 업체로 다 찼어요. 다른 날이나 시각을 골라 주세요.</p> : null}
      {failed ? <p className="mj-error" role="alert">{failed}</p> : null}
    </div>
  );
}
