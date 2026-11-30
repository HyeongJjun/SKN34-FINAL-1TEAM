// 부분 공사 방 고르기 규칙(#252 리뷰): 저장한 방은 방 개수를 바꾸지 않는 한 그대로 둬요.
// 화면(RoomPick) · 기본 정보(info.ts)가 같이 써요. 서버 calc.space_share.ROOM_KINDS와 같은 순서예요.

/** 방(안방 · 작은방 1 · 2). 방을 더할 때 이 순서로 비어 있는 방부터 넣어요 */
export const ROOMS = ["master", "room1", "room2"] as const;
const isRoom = (k: string) => (ROOMS as readonly string[]).includes(k);

/** 고른 공간 중 방(이 순서로) */
export function roomsOf<T extends string>(spaces: readonly T[]): T[] {
  return spaces.filter(isRoom).sort((a, b) => ROOMS.indexOf(a as (typeof ROOMS)[number]) - ROOMS.indexOf(b as (typeof ROOMS)[number]));
}
/** 고른 공간 중 방 수 */
export const roomCount = (spaces: readonly string[]) => roomsOf(spaces).length;

/** 방 개수를 바꿔요. 같은 개수면 그대로, 늘리면 고른 방은 두고 빈 방을 안방부터 더하고, 줄이면 뒤 방부터 빼요. 방 말고 고른 곳은 그대로 */
export function withRooms<T extends string>(spaces: readonly T[], n: number): T[] {
  const have = roomsOf(spaces);
  if (have.length === n) return [...spaces];
  const rest = spaces.filter((k) => !isRoom(k));
  if (n < have.length) return [...have.slice(0, n), ...rest];
  const add = (ROOMS as readonly string[]).filter((k) => !have.includes(k as T)).slice(0, n - have.length) as T[];
  return [...roomsOf([...have, ...add]), ...rest];
}
/** 방 말고 고른 곳만 바꿔요(고른 방은 그대로) */
export function withOthers<T extends string>(spaces: readonly T[], others: readonly T[]): T[] {
  return [...roomsOf(spaces), ...others.filter((k) => !isRoom(k))];
}
