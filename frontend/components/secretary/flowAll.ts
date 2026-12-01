// 재재 '전체' 탭(공정이 둘 이상인 공사): 서버 overview.flow 한 줄 → 대화 말풍선 모양. 글 · 날짜는 서버 값 그대로예요(시험: flowAll.test.mts).
// - 날짜 없는 줄은 '지금' 말(순서 · 같이 담기)이라 먼저 알려 드려요 말풍선으로 보여요
// - 공정끼리 넘겨주는 말 · 지금 말에는 그 공정 탭으로 가는 단추를 달아요
// - 공정 이름은 부르는 쪽이 넘겨요(lib/labels tradeLabel). 마루 · 타일처럼 공정이 늘어도 여기는 그대로예요

export type FlowLine = { kind: string; trade: string | null; prev?: string | null; on: string | null; text: string };
export type FlowCard = { key: string; on: string | null; text: string; alert: boolean; go: { trade: string; label: string } | null };

/** 이 줄에서 갈 공정 탭과 단추 글. 순서 말 · 앞 공정 먼저 끝내기는 앞 공정으로, 넘겨주는 말 · 같이 담기는 뒤 공정으로 */
export function flowGo(l: FlowLine, trades: readonly string[], label: (t: string) => string): FlowCard["go"] {
  const front = l.kind === "order" || l.kind === "before_dates";
  const to = front ? l.prev : l.trade;
  if (!to || !trades.includes(to)) return null;
  const w = label(to);
  if (l.kind === "order") return { trade: to, label: `${w} 먼저 진행하기` };
  if (l.kind === "before_dates") return { trade: to, label: `${w} 날짜 잡으러 가기` };
  if (l.kind === "together") return { trade: to, label: `${w} 업체 담으러 가기` };
  if (l.kind === "handoff_done" || l.kind === "handoff_dates") return { trade: to, label: `${w} 탭으로` };
  if (l.kind === "work_done") return { trade: to, label: `${w} 끝 확인하러 가기` };
  return null;
}

export function flowCards(lines: readonly FlowLine[], trades: readonly string[], label: (t: string) => string): FlowCard[] {
  return lines.map((l, i) => ({
    key: `${l.kind}:${l.trade ?? "-"}:${i}`,
    on: l.on,
    text: l.text,
    alert: l.on == null || l.kind === "work_done" || l.kind.startsWith("handoff") || l.kind === "all_done",
    go: flowGo(l, trades, label),
  }));
}
