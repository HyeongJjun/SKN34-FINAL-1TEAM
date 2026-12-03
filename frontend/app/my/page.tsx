// /my — 내 공사(C42 폰 · D09 웹 2열). 고객만. 서버가 최근에 바뀐 순으로 준 공사를 카드 하나씩 보여요.
// 카드: 공사 이름 · 아파트 · 공정별 8칸 · 업체 수 · 지금 할 일 · 채팅하러 가기. 새 공사는 머리 '인테리어 시작'에서(멘토 #9). 이 고객 소식이 오면 다시 읽어요.
// 웹(≥1024)은 오른쪽 열에 최근 알림 5개 · 모두 읽음(D09). 폰 · 태블릿은 알림 탭에서 봐요.
import { redirect } from "next/navigation";
import { AppHeader } from "@/components/site/AppHeader";
import { Main, PageHead } from "@/components/site/Frame";
import { TabBar } from "@/components/site/TabBar";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { ProjectCards, type MyCard } from "@/components/my/ProjectCards";
import { NotifyFeed, ReadAllAction, type FeedItem } from "@/components/notify/NotifyFeed";
import { listNotifications } from "@/lib/api/notify";
import { LiveRefresh } from "@/components/schedule/LiveRefresh";
import { listMyProjectsV3 } from "@/lib/api/schedule";
import { getVisitBoard } from "@/lib/api/visit";
import { projectName } from "@/lib/guest/info";
import { requireRoleV3b as requireRole } from "@/lib/mock/v3b/session";
import m from "@/components/my/myPage.module.css";

export const metadata = { title: "내 공사" };

export default async function MyPage() {
  await requireRole("customer", "/my");
  const [mine, notes] = await Promise.all([listMyProjectsV3(), listNotifications().catch(() => null)]);
  // 공사가 하나뿐이고 진행 중이면 목록을 거치지 않고 그 공사 재재 화면으로 가요(12/3)
  if (mine.length === 1 && mine[0].phase !== "done") redirect(`/projects/${encodeURIComponent(mine[0].id)}/assistant`);
  const names = new Map(mine.map((p) => [p.id, projectName(p.emd, p.region, p.trades, p.title)]));
  const feed: FeedItem[] = (notes?.items ?? []).slice(0, 5).map((n) => ({
    id: n.id, body: n.body, link: n.link, at: n.created_at, read: n.read,
    sub: n.project_id ? names.get(n.project_id) : undefined,
  }));
  const cards: MyCard[] = await Promise.all(
    mine.map(async (p) => {
      // 공정 없이 불러 이 공사 모든 공정의 업체 상태를 받아요(#234 리뷰: 도배 + 목공 공사에서 한 공정 업체가 빠짐)
      const board = p.vendors.length ? await getVisitBoard(p.id).catch(() => null) : null;
      return { p, name: names.get(p.id) ?? projectName(p.emd, p.region, p.trades, p.title), rows: board?.board ?? null };
    }),
  );

  return (
    <>
      <AppHeader phone={{ title: "내 공사" }} />
      <Main>
        <PageHead
          title="내 공사"
          desc={mine.length ? `${mine.length}건 · 최근에 바뀐 순서` : undefined}
        />
        <div className={m.cols}>
          <div className={m.main}>
            {cards.length ? (
              <ProjectCards items={cards} />
            ) : (
              <EmptyState icon="home" title="아직 만든 공사가 없어요" action={<Button href="/start">인테리어 받기</Button>}>
                집 정보와 공정을 넣으면 시장견적서와 예상 공정표를 받아요
              </EmptyState>
            )}
          </div>
          {feed.length && notes ? (
            <aside className={m.side} aria-labelledby="my-notif">
              <div className={m.sideHead}>
                <h2 id="my-notif" className={m.sideTitle}>알림</h2>
                {notes.unread ? <ReadAllAction /> : null}
              </div>
              <NotifyFeed items={feed} unread={notes.unread} />
            </aside>
          ) : null}
        </div>
      </Main>
      <TabBar />
      <LiveRefresh />
    </>
  );
}
