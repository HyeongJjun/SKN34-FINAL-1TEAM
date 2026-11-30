// /projects/{id}/schedule — 공사 날짜 · 추가 금액 · 공사 끝 확인(?view=dates|extra|done)
// 2026-11-27 사용자: 옛 화면이 나오지 않게 재재 화면(/projects/{id}/assistant)의 같은 창 · 보드 칸으로 보내요.
// 알림 · 메일 · 공유 주소는 그대로 두고 여기서 넘겨요. 남의 공사 · 없는 공사는 재재 화면이 404예요.
import { redirect } from "next/navigation";
import { scheduleRedirect } from "@/components/secretary/boardLink";

export const metadata = { title: "공사 일정" };

export default async function Page({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<{ view?: string | string[]; trade?: string | string[] }> }) {
  const [{ id }, { view, trade }] = await Promise.all([params, searchParams]);
  // 보기(?view=) · 공정(?trade=)도 넘겨요(알림이 가리킨 그 공정 · 그 일 화면, #249 리뷰)
  redirect(scheduleRedirect(id, view, trade));
}
