"use client";
// 부분 공사 공간 고르기(11/29): 방은 개수(안 함 · 1 · 2 · 3개)로 골라 안방부터 차례로 넣고, 나머지 곳은 칩으로 골라요.
// 저장한 방(예: 작은방 2)은 방 개수를 바꾸지 않는 한 그대로 보이고 그대로 보내요(#252 리뷰).
// 목공 · 도배 탭이 같이 써요. 보내는 값은 서버 공간 종류 그대로(master · room1 · room2 · living …).
import { ChoiceChips } from "@/components/ui/ChoiceChip";
import { Segmented } from "@/components/ui/Segmented";
import { OTHER_SPACES, ROOM_KINDS, roomsOf, spaceLabel, withOthers, withRooms, type SpaceKind } from "@/lib/guest/info";
import s from "./RoomPick.module.css";

export function RoomPick({ value, onChange, error, what, without = [] }: {
  value: readonly SpaceKind[];
  onChange: (v: SpaceKind[]) => void;
  error?: string;
  /** '도배' · '목공': 묶음 이름과 요약에 써요 */
  what: string;
  /** 고를 수 없는 곳(마루는 현관 빼요, #276) */
  without?: readonly SpaceKind[];
}) {
  const rooms = roomsOf(value).map(spaceLabel);
  const n = rooms.length;
  const others = value.filter((k) => !ROOM_KINDS.includes(k));
  const all = [...rooms, ...others.map(spaceLabel)];
  return (
    <div className={s.wrap}>
      <div className={s.block}>
        <span className={s.lab}>방 <small>· {what}할 방 개수</small></span>
        <Segmented legend={`${what}할 방 개수`} hideLegend full value={String(n)} onChange={(v) => onChange(withRooms(value as SpaceKind[], Number(v)))}
          options={[0, 1, 2, 3].map((k) => ({ value: String(k), label: k ? `${k}개` : "안 함" }))} />
        <p className={s.hint}>{n ? `고른 방: ${rooms.join(" · ")}` : "방은 빼고 아래 곳만 해요"}</p>
      </div>
      <ChoiceChips multiple legend="그 밖의 곳" value={others} onChange={(v) => onChange(withOthers(value, v as SpaceKind[]))}
        options={OTHER_SPACES.filter((k) => !without.includes(k)).map((k) => ({ value: k, label: spaceLabel(k) }))} />
      <p className={s.sum} role="status"><b>고른 곳</b>{all.length ? all.join(" · ") : "아직 고른 곳이 없어요"}</p>
      {error ? <p className="mj-error" role="alert">{error}</p> : null}
    </div>
  );
}
