// 원하는 공사 '하고 싶은 공사' 칩 · 오류 칸 시험(#234): pnpm test:unit
import assert from "node:assert/strict";
import { test } from "node:test";
import { canSubmit, firstErrorId, pickTrades } from "./workTab.ts";

const none = { mok: false, dobae: true, jang: false, flo: false };

test("칩 고르기: 고른 칩만 켜요. 장판과 마루는 새로 고른 쪽만 남아요", () => {
  assert.deepEqual(pickTrades(none, ["mokgong", "dobae"]), { mok: true, dobae: true, jang: false, flo: false });
  assert.deepEqual(pickTrades(none, ["dobae", "jangpan"]), { mok: false, dobae: true, jang: true, flo: false });
  // 장판을 고른 뒤 마루를 누르면 장판이 꺼져요
  assert.deepEqual(pickTrades({ ...none, jang: true }, ["dobae", "jangpan", "floor"]), { mok: false, dobae: true, jang: false, flo: true });
  // 마루를 고른 뒤 장판을 누르면 마루가 꺼져요
  assert.deepEqual(pickTrades({ ...none, flo: true }, ["dobae", "floor", "jangpan"]), { mok: false, dobae: true, jang: true, flo: false });
  assert.deepEqual(pickTrades(none, []), { mok: false, dobae: false, jang: false, flo: false }); // 도배를 끄면 끈 그대로(화면이 오류를 보여요)
  assert.equal(pickTrades(none, ["tile"]).dobae, false); // 타일(준비 중)은 공정을 켜지 않아요
});

test("제출할 때: 화면 위에서부터 첫 오류 칸으로 옮겨요", () => {
  assert.equal(firstErrorId(["mokgong"], true), "inf-mokgong");
  assert.equal(firstErrorId(["mokSpaces", "floor"], true), "inf-mokgong"); // 부분 목공 공간도 목공 자세히 칸으로
  assert.equal(firstErrorId(["floor", "grade"], true), "inf-floor"); // 마루 칸이 도배 칸보다 위(공사 순서)
  assert.equal(firstErrorId(["floor", "mokgong"], true), "inf-mokgong");
  assert.equal(firstErrorId(["floor"], false), "inf-trades"); // 도배를 끄면 칩 줄이 먼저
  assert.equal(firstErrorId(["region", "tile"], true), null); // 이 카드 밖 칸 · 준비 중 공정은 옮기지 않아요
  assert.equal(firstErrorId([], true), null);
});

test("제출 막기(#278 리뷰): 도배를 끄면 오류 칸이 없어도 손님 · 회원 · 고치기 모두 제출하지 않아요", () => {
  // 화면 칩에서 도배를 꺼도 toHomeInfo는 늘 도배를 보내서, 막지 않으면 끈 도배가 공사 · 표준견적서에 들어가요
  assert.equal(canSubmit([], false), false);
  assert.equal(canSubmit(["grade"], false), false);
  assert.equal(canSubmit(["grade"], true), false); // 오류 칸이 있으면 막아요
  assert.equal(canSubmit([], true), true);
});
