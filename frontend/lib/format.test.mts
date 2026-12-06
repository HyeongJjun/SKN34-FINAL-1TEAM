import assert from "node:assert/strict";
import { test } from "node:test";
import { areaText, stripEvidenceSuffix, supplyPyeongText } from "./format.ts";

test("화면에서만 목공 근거 번호를 숨기고 일반 문장은 유지", () => {
  assert.equal(stripEvidenceSuffix("문틀과 몰딩은 다릅니다. [근거 1, 2]"), "문틀과 몰딩은 다릅니다.");
  assert.equal(stripEvidenceSuffix("[목공] 실제 답변"), "[목공] 실제 답변");
  assert.equal(stripEvidenceSuffix("강마루와 강화마루는 다릅니다."), "강마루와 강화마루는 다릅니다.");
});

test("전용 84.9㎡의 견적 평형은 공급 환산값으로 구분해 표시", () => {
  assert.equal(`${areaText("84.9", "exclusive")} · ${supplyPyeongText(30.8, "exclusive")}`, "전용 84.9㎡ · 공급 환산 약 30.8평");
  assert.equal(supplyPyeongText("30.80", "exclusive"), "공급 환산 약 30.8평");
});

test("공급면적과 기준 없는 견적 평형은 공급 기준으로 표시", () => {
  assert.equal(supplyPyeongText("25.70", "supply"), "공급 기준 25.7평");
  assert.equal(supplyPyeongText(32), "공급 기준 32평");
});
