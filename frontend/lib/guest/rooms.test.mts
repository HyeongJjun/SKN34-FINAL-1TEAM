import assert from "node:assert/strict";
import { test } from "node:test";
import { roomCount, roomsOf, withOthers, withRooms } from "./rooms.ts";

// #252 리뷰: 작은방 2를 저장한 공사를 열면 안방으로 보이고, 거실만 더해도 작은방 2가 안방으로 바뀌던 것
test("저장한 방은 그대로 보이고 그대로 보내요", () => {
  const saved = ["room2"];
  assert.deepEqual(roomsOf(saved), ["room2"]); // 안방으로 바꿔 보이지 않아요
  assert.equal(roomCount(saved), 1);
  assert.deepEqual(withOthers(saved, ["living"]), ["room2", "living"]); // 거실만 더하면 방은 그대로
  assert.deepEqual(withOthers(["room1", "living", "kitchen"], ["kitchen"]), ["room1", "kitchen"]); // 그 밖의 곳만 바뀜
  assert.deepEqual(withRooms(["room2", "living"], 1), ["room2", "living"]); // 같은 개수를 다시 눌러도 그대로
});

test("방 개수를 바꾸면: 늘리면 빈 방을 안방부터 더하고, 줄이면 뒤 방부터 빼요", () => {
  assert.deepEqual(withRooms(["room2", "living"], 2), ["master", "room2", "living"]);
  assert.deepEqual(withRooms(["room2"], 3), ["master", "room1", "room2"]);
  assert.deepEqual(withRooms([], 2), ["master", "room1"]);
  assert.deepEqual(withRooms(["master", "room2", "entry"], 1), ["master", "entry"]);
  assert.deepEqual(withRooms(["room1", "room2"], 0), []);
  // 순서가 섞여 저장돼도 방은 안방 · 작은방 1 · 2 순서로
  assert.deepEqual(roomsOf(["living", "room2", "master"]), ["master", "room2"]);
});

test("도배 · 목공 탭이 같은 규칙: 목공 공간도 저장한 방을 지켜요", () => {
  const mok = ["room1", "living"];
  assert.deepEqual(withOthers(mok, ["living", "hall"]), ["room1", "living", "hall"]);
  assert.deepEqual(withRooms(mok, 2), ["master", "room1", "living"]);
});
