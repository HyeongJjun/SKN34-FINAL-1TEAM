import { notFound } from "next/navigation";
import { MokPriceForm } from "@/components/pro/prices/MokPriceForm";
import { PriceForm } from "@/components/pro/prices/PriceForm";
import { ProHeader } from "@/components/pro/Shell";
import { Main } from "@/components/site/Frame";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { approvedVendorGate, getMyMokPrices, getMyPricesV3, getMyProfile } from "@/lib/api/vendor";

export const metadata = { title: "단가" };

// 도배 단가(D02 d_price, 1201~1208) · 목공 단가(목공 표준 행, 이슈 4). 승인된 업체만.
export default async function VendorPricesPage({ params }: { params: Promise<{ trade: string }> }) {
  const { trade } = await params;
  if (trade !== "dobae" && trade !== "mokgong") notFound();
  const me = await approvedVendorGate(`/vendor/prices/${trade}`);
  const header = <ProHeader me={me} phone={{ title: trade === "dobae" ? "도배 단가" : "목공 단가", back: "/vendor/profile" }} />;
  if (trade === "mokgong") {
    const [prices, profile] = await Promise.all([getMyMokPrices(), getMyProfile().catch(() => null)]);
    if (!prices) {
      return (
        <>
          {header}
          <Main narrow>
            <EmptyState icon="doc" as="h1" title="단가표를 불러오지 못했어요" action={<Button variant="text" arrow href="/vendor/profile">업체 정보</Button>}>잠시 뒤 다시 열어 주세요.</EmptyState>
          </Main>
        </>
      );
    }
    return (
      <>
        {header}
        <MokPriceForm prices={prices} taxKind={profile?.tax_kind ?? "general"} />
      </>
    );
  }
  const [prices, profile] = await Promise.all([getMyPricesV3("dobae"), getMyProfile().catch(() => null)]);
  if (!prices) {
    return (
      <>
        {header}
        <Main narrow>
          <EmptyState icon="doc" as="h1" title="단가표를 불러오지 못했어요" action={<Button variant="text" arrow href="/vendor/profile">업체 정보</Button>}>잠시 뒤 다시 열어 주세요.</EmptyState>
        </Main>
      </>
    );
  }
  return (
    <>
      {header}
      <PriceForm prices={prices} taxKind={prices.example?.tax_kind ?? profile?.tax_kind ?? "general"} homeLabel={prices.example_home} />
    </>
  );
}
