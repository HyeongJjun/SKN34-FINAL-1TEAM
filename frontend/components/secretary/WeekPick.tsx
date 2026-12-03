"use client";
// 실측 날짜 한 장에서 맞추기(12/1 B안 시안 schedule.html): 업체 줄 × 날짜 8칸. 칸마다 그 업체가 받을 수 있는 반나절 단추,
// 고르면 '✓ 골랐어요', 같은 반나절을 두 곳이 고르면 '겹쳐요', 못 받는 날은 빈칸. 날짜 · 반나절은 서버 값(GET …/open-days) 그대로예요.
import { useEffect, useState } from "react";
import { call, errorText, type Schemas } from "@/lib/backend/client";
import { dateShort } from "@/lib/format";
import type { DayPick } from "@/components/visit/OpenDayPicker";
import s from "./week.module.css";

type Day = Schemas["VisitOpenDayOut"];
const HALF = { am: "오전", pm: "오후" } as const;
const SPAN = 8;

/** YYYY-MM-DD에서 n일 뒤(보는 칸 범위만 정해요) */
function plus(iso: string, n: number): string {
  const d = new Date(`${iso}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

export function WeekPick({ pid, vendors, today, value, onChange }: {
  pid: string;
  vendors: { vendor_id: string; name: string; sub?: string }[];
  today: string;
  value: Record<string, DayPick | null>;
  onChange: (vendorId: string, x: DayPick | null) => void;
}) {
  const [got, setGot] = useState<Record<string, Day[] | string> | null>(null);
  const key = vendors.map((v) => v.vendor_id).join(",");
  useEffect(() => {
    let live = true;
    const q = new URLSearchParams({ start: plus(today, 1), end: plus(today, 42) });
    void Promise.all(key.split(",").filter(Boolean).map((id) =>
      call<Schemas["VisitOpenDaysOut"]>("GET", `/projects/${pid}/vendors/${encodeURIComponent(id)}/open-days?${q}`)
        .then((x) => [id, x.days] as const, (e) => [id, errorText(e)] as const)))
      .then((xs) => { if (live) setGot(Object.fromEntries(xs)); });
    return () => { live = false; };
  }, [pid, key, today]);
  // 첫 칸: 어느 업체든 받을 수 있는 가장 이른 날
  const first = got ? Object.values(got).flatMap((x) => (typeof x === "string" ? [] : x.map((d) => d.day))).sort()[0] ?? plus(today, 1) : null;
  const [start, setStart] = useState<string | null>(null);
  const from = start ?? first;
  if (!got || !from) return <p className={s.note} role="status">업체가 받을 수 있는 날을 불러오는 중이에요</p>;
  const days = Array.from({ length: SPAN }, (_, i) => plus(from, i));
  const open = (id: string, day: string) => { const x = got[id]; return typeof x === "string" ? [] : x.find((d) => d.day === day)?.halves ?? []; };
  const clash = (id: string, day: string, h: "am" | "pm") => vendors.some((v) => v.vendor_id !== id && value[v.vendor_id]?.day === day && value[v.vendor_id]?.half === h);
  const n = vendors.filter((v) => value[v.vendor_id]).length;
  const first0 = first ?? from;
  return (
    <div className={s.wrap}>
      <div className={s.top}>
        <b className="mj-num">{dateShort(days[0])} ~ {dateShort(days[SPAN - 1])}</b>
        <span className={s.nav}>
          <button type="button" disabled={from <= first0} onClick={() => setStart(plus(from, -7))} aria-label="앞 주">‹</button>
          <button type="button" disabled={from >= plus(today, 35)} onClick={() => setStart(plus(from, 7))} aria-label="다음 주">›</button>
        </span>
      </div>
      <div className={s.scroll}>
        <table className={s.table}>
          <caption className="mj-sr">업체 줄 · 날짜 칸으로 실측 반나절 고르기</caption>
          <thead>
            <tr>
              <th scope="col">업체</th>
              {days.map((d) => { const [md, w] = dateShort(d).split("("); const wd = w.replace(")", ""); return <th key={d} scope="col" className={wd === "토" || wd === "일" ? s.we : undefined}><small>{wd}</small>{md.split(".")[1]}</th>; })}
            </tr>
          </thead>
          <tbody>
            {vendors.map((v) => (
              <tr key={v.vendor_id}>
                <th scope="row"><b>{v.name}</b>{v.sub ? <small>{v.sub}</small> : null}{typeof got[v.vendor_id] === "string" ? <small className={s.bad}>못 불러왔어요</small> : null}</th>
                {/* 이 주에 받을 수 있는 날이 없으면 줄 하나로 알려요(시안: '희망일 뒤만 돼서 뺐어요' 줄) */}
                {typeof got[v.vendor_id] !== "string" && !days.some((d) => open(v.vendor_id, d).length) ? (
                  <td colSpan={SPAN} className={s.rowNote}>이 주에는 받을 수 있는 날이 없어요. › 로 다음 주를 봐 주세요.</td>
                ) : days.map((d) => {
                  const hs = open(v.vendor_id, d);
                  return (
                    <td key={d}>
                      {hs.length ? hs.map((h) => {
                        const on = value[v.vendor_id]?.day === d && value[v.vendor_id]?.half === h;
                        const bad = clash(v.vendor_id, d, h);
                        return (
                          <button key={h} type="button" aria-pressed={on} aria-label={`${v.name} ${dateShort(d)} ${HALF[h]}${bad ? " · 시간 겹침" : ""}`}
                            className={[s.slot, on ? s.on : "", bad ? s.clash : ""].join(" ")} onClick={() => onChange(v.vendor_id, on ? null : { day: d, half: h })}>
                            {HALF[h]}<small>{on ? (bad ? "시간 겹침" : "✓ 골랐어요") : bad ? "시간 겹침" : ""}</small>
                          </button>
                        );
                      }) : <span className={s.none} aria-hidden="true" />}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className={s.legend}><span className={s.lOn} />고른 반나절 <span className={s.lBad} />시간이 겹치는 날 <span className={s.lNone} />못 받는 날 <b className="mj-num">고른 날 {n}/{vendors.length}</b></p>
    </div>
  );
}
