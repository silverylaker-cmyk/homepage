import { expect, test } from "@playwright/test";

test("body explorer selects regions and opens the matching care page", async ({ page }) => {
  await page.goto("/");
  const panel = page.locator("#region-panel");
  await expect(panel.getByRole("heading", { name: /궁금한 부위를/ })).toBeVisible();
  await page.getByRole("button", { name: "귀 선택" }).click();
  await expect(panel.getByRole("heading", { name: "귀 증상" })).toBeVisible();
  await expect(panel.getByRole("link", { name: /난청·이명 자세히 보기/ })).toHaveAttribute("href", "/care/hearing-tinnitus/");
  await page.getByRole("group", { name: "부위 이름으로 선택" }).getByRole("button", { name: "코" }).click();
  await expect(panel.getByRole("heading", { name: "코 증상" })).toBeVisible();
  await page.getByRole("button", { name: "입 선택" }).click();
  await expect(panel.getByRole("link", { name: /암 자세히 보기/ })).toHaveAttribute("href", "/care/head-neck-cancer/");
  await page.getByRole("button", { name: "목 선택" }).focus();
  await page.keyboard.press("Enter");
  await expect(panel.getByRole("heading", { name: "목 부위" })).toBeVisible();
  await page.getByRole("button", { name: /선택 초기화/ }).click();
  await expect(panel.getByRole("heading", { name: /궁금한 부위를/ })).toBeVisible();
  await page.getByRole("button", { name: "코 선택" }).focus();
  await page.keyboard.press("Space");
  await expect(panel.getByRole("heading", { name: "코 증상" })).toBeVisible();
  await panel.getByRole("link", { name: /만성·알레르기 비염 자세히 보기/ }).click();
  await expect(page).toHaveURL(/\/care\/rhinitis\/?$/);
});

test("mobile menu and FAQ controls work", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  const menu = page.locator(".menu-toggle");
  await menu.click();
  await expect(menu).toHaveAttribute("aria-expanded", "true");
  await page.keyboard.press("Escape");
  await expect(menu).toHaveAttribute("aria-expanded", "false");
  await expect(menu).toBeFocused();
  const tabs = page.getByRole("navigation", { name: "하단 탭" });
  await expect(tabs).toBeVisible();
  await tabs.getByRole("link", { name: "증상·질환" }).click();
  await expect(page).toHaveURL(/\/care\/?$/);
  await expect(tabs.getByRole("link", { name: "증상·질환" })).toHaveAttribute("aria-current", "page");
  await page.goto("/faq");
  await page.getByText("암과 두경부 종양은 같은 뜻인가요?").click();
  await expect(page.getByText(/양성과 악성 종양이 모두 포함/)).toBeVisible();
});

for (const width of [360, 390, 768, 1440]) {
  test(`homepage has no horizontal overflow at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/");
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(1);
    await page.screenshot({ path: `artifacts/home-${width}.png`, fullPage: true });
  });
}

test("care links remain available with JavaScript disabled", async ({ browser }) => {
  const context = await browser.newContext({ javaScriptEnabled: false });
  const page = await context.newPage();
  await page.goto("http://127.0.0.1:3000/");
  await expect(page.getByRole("link", { name: /암/ }).first()).toBeVisible();
  await context.close();
});

test("main information pages render without overflow on mobile and desktop", async ({ page }) => {
  for (const width of [390, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    for (const path of ["/care", "/care/head-neck-cancer", "/examinations", "/faq", "/health", "/privacy"]) {
      await page.goto(path);
      await expect(page.locator("h1")).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth), `${path} at ${width}px`).toBeLessThanOrEqual(1);
    }
  }
});

test("question box answers with static matching and highlights the face region", async ({ page }) => {
  await page.goto("/");
  const input = page.getByRole("textbox", { name: "궁금한 증상이나 질문" });
  const panel = page.locator("#region-panel");
  await input.fill("귀에서 삐 소리가 계속 나요");
  await input.press("Enter");
  await expect(page.locator(".ask-answer").getByRole("heading", { name: "귀 증상 안내" })).toBeVisible();
  await expect(page.getByRole("button", { name: "귀 선택" })).toHaveAttribute("aria-pressed", "true");
  await expect(panel.getByRole("heading", { name: "귀 증상" })).toBeVisible();
  await page.getByRole("group", { name: "예시 질문" }).getByRole("button", { name: "코막힘이 오래가요" }).click();
  await expect(page.locator(".ask-answer").getByRole("heading", { name: "코 증상 안내" })).toBeVisible();
  await expect(page.getByRole("button", { name: "코 선택" })).toHaveAttribute("aria-pressed", "true");
  await input.fill("입안에 상처가 안 나아요");
  await page.getByRole("button", { name: "질문 보내기" }).click();
  await expect(page.getByRole("button", { name: "입 선택" })).toHaveAttribute("aria-pressed", "true");
  await input.fill("숨이 안 쉬어져요");
  await input.press("Enter");
  await expect(page.locator(".ask-answer").getByRole("heading", { name: /119/ })).toBeVisible();
  await input.fill("혹시 주말에도 하나요");
  await input.press("Enter");
  await expect(page.locator(".ask-answer").getByRole("heading", { name: "시간·위치 문의" })).toBeVisible();
});

test("clinic name, logo, and clinic-only pages stay hidden before opening", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle("귀코목 알지");
  const body = await page.locator("body").innerText();
  for (const word of ["알지 이비인후과", "신매", "RG ENT", "비급여", "병원소개", "이용안내", "진료 안내", "진료안내"]) expect(body, word).not.toContain(word);
  for (const path of ["/about/", "/visit/", "/fees/", "/notices/"]) {
    const response = await page.goto(path);
    expect(response?.status(), path).toBe(404);
    await expect(page.getByRole("heading", { level: 1, name: "페이지를 찾을 수 없어요" })).toBeVisible();
    expect(await page.title(), path).not.toMatch(/병원소개|이용안내|비급여|소식/);
  }
});
