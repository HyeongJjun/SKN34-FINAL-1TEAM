import { expect, test } from "@playwright/test";
import { loginApi } from "./support/api";
import { DEMO } from "./support/env";

for (const target of ["/admin/demo", "/admin/demo?all=1", "/admin/vendors"]) {
  test(`로그인하지 않은 관리 화면은 원래 주소로 복귀: ${target}`, async ({ page }) => {
    await page.goto(target);
    await expect(page).toHaveURL((url) => url.pathname === "/login" && url.searchParams.get("next") === target);
  });
}

test("고객은 관리자 시연 화면에 들어갈 수 없어요", async ({ page }) => {
  await loginApi(page.context(), DEMO.c01);
  await page.goto("/admin/demo");
  await expect(page).toHaveURL((url) => url.pathname === "/my");
});

test("관리자는 로그인 뒤 원래 시연 화면으로 돌아와요", async ({ page }) => {
  await page.goto("/admin/demo?all=1");
  await expect(page).toHaveURL((url) => url.pathname === "/login" && url.searchParams.get("next") === "/admin/demo?all=1");
  await loginApi(page.context(), DEMO.admin);
  await page.reload();
  await expect(page).toHaveURL((url) => url.pathname === "/admin/demo" && url.searchParams.get("all") === "1");
  await page.goto("/admin/vendors");
  await expect(page).toHaveURL((url) => url.pathname === "/admin/vendors");
});
