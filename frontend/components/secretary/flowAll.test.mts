// 재재 '전체' 탭 흐름 말풍선 시험: pnpm test:unit
import assert from "node:assert/strict";
import { test } from "node:test";
import { flowCards, flowGo } from "./flowAll.ts";

const T = ["mokgong", "dobae", "jangpan"];
const L = (t: string) => ({ dobae: "도배", mokgong: "목공", jangpan: "장판", floor: "마루" })[t] ?? t;

test("순서 말은 앞 공정 탭으로, 넘겨주는 말 · 같이 담기는 뒤 공정 탭으로", () => {
  assert.deepEqual(flowGo({ kind: "order", trade: "dobae", prev: "mokgong", on: null, text: "" }, T, L), { trade: "mokgong", label: "목공 먼저 진행하기" });
  assert.deepEqual(flowGo({ kind: "together", trade: "dobae", prev: "mokgong", on: null, text: "" }, T, L), { trade: "dobae", label: "도배 업체 담으러 가기" });
  assert.deepEqual(flowGo({ kind: "handoff_done", trade: "dobae", prev: "mokgong", on: "2026-12-10", text: "" }, T, L), { trade: "dobae", label: "도배 탭으로" });
  assert.deepEqual(flowGo({ kind: "work_done", trade: "mokgong", on: "2026-12-10", text: "" }, T, L), { trade: "mokgong", label: "목공 끝 확인하러 가기" });
  assert.deepEqual(flowGo({ kind: "before_dates", trade: "dobae", prev: "mokgong", on: null, text: "" }, T, L), { trade: "mokgong", label: "목공 날짜 잡으러 가기" });
});

test("지난 일 · 이 공사에 없는 공정은 단추 없음", () => {
  assert.equal(flowGo({ kind: "asked", trade: "dobae", on: "2026-12-02", text: "" }, T, L), null);
  assert.equal(flowGo({ kind: "standard", trade: null, on: "2026-12-01", text: "" }, T, L), null);
  assert.equal(flowGo({ kind: "handoff_done", trade: "floor", prev: "dobae", on: "2026-12-10", text: "" }, T, L), null);
});

test("공정이 늘어도(장판) 같은 규칙: 도배 → 장판 넘겨주기", () => {
  assert.deepEqual(flowGo({ kind: "handoff_dates", trade: "jangpan", prev: "dobae", on: "2026-12-12", text: "" }, T, L), { trade: "jangpan", label: "장판 탭으로" });
});

test("날짜 없는 말 · 넘겨주는 말 · 끝 알림은 먼저 알려 드려요", () => {
  const out = flowCards([
    { kind: "standard", trade: null, on: "2026-12-01", text: "표준견적서를 받았어요" },
    { kind: "handoff_done", trade: "dobae", prev: "mokgong", on: "2026-12-10", text: "목공 공사가 끝났어요. 이제 도배 차례예요" },
    { kind: "together", trade: "dobae", prev: "mokgong", on: null, text: "…" },
  ], T, L);
  assert.deepEqual(out.map((c) => c.alert), [false, true, true]);
  assert.equal(new Set(out.map((c) => c.key)).size, 3);
  assert.equal(out[0].text, "표준견적서를 받았어요");
});

test("업체가 안 옴 · 답 없음(12/2 6B)은 먼저 알리고 그 공정 업체 칸으로", () => {
  const line = { kind: "visit_lost", trade: "dobae", on: "2026-12-06", text: "…", who: "솔로도배" };
  assert.deepEqual(flowGo(line, T, L), { trade: "dobae", label: "도배 업체 다시 고르기", step: 2 });
  const [c] = flowCards([line], T, L);
  assert.equal(c.alert, true);
  assert.equal(c.kind, "visit_lost");
});
