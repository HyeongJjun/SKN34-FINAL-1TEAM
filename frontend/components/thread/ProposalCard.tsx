"use client";
// 업체가 다른 날을 제안하면 고객 채팅에 카드로 보여요(12/4 멘토 피드백 9 · 추천 3A).
// 제안한 날 가운데 하나를 누르면 수락(POST …/visits/{vid}/proposal/pick). 다른 날은 채팅으로 말해요.
// 날짜 · 반나절은 서버가 준 제안 값 그대로예요. 수락은 사람이 누른 요청으로만 가요.
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { call, errorText, type Schemas } from "@/lib/backend/client";
import { dateShort } from "@/lib/format";
import s from "./thread.module.css";

type Pick = Schemas["VisitPickOut"];
type Slot = Schemas["SlotOut"];
const HALF: Record<string, string> = { am: "오전", pm: "오후" };

export function ProposalCard({ projectId, visitId, vendor, tick }: {
  projectId: string;
  visitId: string;
  vendor: string;
  /** 새 글이 오거나 실측 상태가 바뀌면 값이 달라져요. 달라지면 제안을 다시 읽어요 */
  tick: number;
}) {
  const router = useRouter();
  const [slots, setSlots] = useState<Slot[]>([]);
  const [busy, setBusy] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const enc = encodeURIComponent;
  useEffect(() => {
    let live = true;
    call<Pick>("GET", `/projects/${enc(projectId)}/visits/${enc(visitId)}`)
      .then((x) => { if (live) setSlots(x.proposal?.status === "open" ? x.proposal.slots : []); })
      .catch(() => { if (live) setSlots([]); });
    return () => { live = false; };
  }, [projectId, visitId, tick, enc]);

  async function accept(x: Slot) {
    if (busy) return;
    const key = `${x.day}-${x.half}`;
    setBusy(key);
    setErr(null);
    try {
      await call("POST", `/projects/${enc(projectId)}/visits/${enc(visitId)}/proposal/pick`, { day: x.day, half: x.half });
      setSlots([]);
      setDone(dateShort(x.day));
      router.refresh();
    } catch (e) {
      setErr(errorText(e));
    } finally {
      setBusy(null);
    }
  }

  if (done) return <p className={s.offerDone} role="status">{done}로 수락했어요. 실측 날짜가 정해졌어요.</p>;
  if (!slots.length) return null;
  // 같은 날 오전 · 오후를 둘 다 냈을 때만 반나절을 붙여요
  const both = (day: string) => slots.filter((y) => y.day === day).length > 1;
  return (
    <div className={s.offer} role="group" aria-label={`${vendor}이 제안한 실측 날짜`}>
      <p className={s.offerT}><b>{vendor}이 다른 날을 제안했어요</b><small>수락하면 실측 날짜가 정해져요 · 다른 날은 채팅으로 말해 주세요</small></p>
      <div className={s.offerActs}>
        {slots.map((x) => (
          <Button key={`${x.day}-${x.half}`} size="sm" busy={busy === `${x.day}-${x.half}`} disabled={busy != null} onClick={() => void accept(x)}>
            {dateShort(x.day)}{both(x.day) ? ` ${HALF[x.half] ?? ""}` : ""} 수락
          </Button>
        ))}
      </div>
      {err ? <p className={s.inputErr} role="alert">{err}</p> : null}
    </div>
  );
}
