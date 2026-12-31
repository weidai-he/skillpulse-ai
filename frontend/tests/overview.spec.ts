import { test, expect, Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
const live = !!process.env.SKILLPULSE_WEB_URL;
async function accessible(page: Page) {
  const a = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(a.violations.map((v) => [v.id, v.nodes.map((n) => n.target)])).toEqual(
    [],
  );
}
test("demo data, navigation, filters and mobile layout", async ({
  page,
  request,
}) => {
  const read = async (state = "") =>
    (
      await (
        await request.get("/api/v1/analytics/workspace?mode=demo" + state)
      ).json()
    ).postings.toLocaleString("en-US");
  await page.goto("/?mode=demo");
  await expect(page.getByText(/Synthetic demonstration\./)).toBeVisible();
  const value = page.locator(".metric strong").first();
  await expect(value).toHaveText(await read(), { timeout: 30000 });
  await expect(page.locator(".mapZone svg>path")).toHaveCount(51);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByLabel("State", { exact: true }).selectOption("CA");
  await expect(value).toHaveText(await read("&state=CA"));
  await page.getByLabel("Open navigation").click();
  await page.getByRole("link", { name: "Skill Intelligence" }).click();
  await expect(
    page.getByRole("table", { name: "Skill rankings" }),
  ).toBeVisible();
  await expect(page.getByLabel("State", { exact: true })).toHaveValue("CA");
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await page.getByRole("button", { name: "More filters" }).click();
  await expect(page.getByLabel("Metropolitan area")).toBeDisabled();
  await page.getByLabel("Work arrangement").selectOption("remote");
  await page.getByText("Apply filters").click();
  await expect(page).toHaveURL(/arrangement=remote/);
});
test("recovers from API failure", async ({ page }) => {
  await page.route("**/analytics/workspace**", (r) =>
    r.fulfill({ status: 503 }),
  );
  await page.goto("/?mode=demo");
  await expect(page.getByText("Market data unavailable")).toBeVisible();
  await page.unroute("**/analytics/workspace**");
  await page.getByRole("button", { name: "Retry" }).click();
  await expect(page.getByText("Posting activity")).toBeVisible();
});
test("light and dark desktop accessibility", async ({ page }) => {
  await page.goto(live ? "/" : "/?mode=demo");
  await expect(page.locator(".metric").first()).toBeVisible();
  await accessible(page);
  await page.getByRole("button", { name: "Collapse navigation" }).click();
  await page.getByLabel("Dark mode").click();
  await expect(page.locator(".shell")).toHaveClass(/dark/);
  await accessible(page);
});
test.describe("indexed local research", () => {
  test("reviewed private release and sector filter", async ({
    page,
    request,
  }) => {
    test.skip(
      !process.env.PW_PRIVATE_RELEASE,
      "Requires reviewed employer data",
    );
    const version = process.env.PW_PRIVATE_RELEASE!;
    await page.goto("/research");
    await expect(
      page.getByRole("heading", { name: /Reviewed sample · 836/ }),
    ).toBeVisible();
    await expect(page.getByText(/Only 21\/460/)).toBeVisible();
    await expect(page.getByText(/Across 371 Data Scientist/)).toBeVisible();
    const api = await request.get(
      "/api/v1/analytics/workspace?release=" + version,
    );
    expect(api.ok()).toBeTruthy();
    const expected = await api.json();
    expect(expected.postings).toBeGreaterThan(0);
    await page.goto("/");
    await expect(page.locator(".metric").first()).toBeVisible();
    await page.getByRole("button", { name: /More filters/ }).click();
    await page
      .getByLabel("Dataset version")
      .selectOption(version.replace("private-", "combined-"));
    await page.getByRole("button", { name: "Apply filters" }).click();
    await expect(page.getByText(/Stapply metadata snapshot/)).toBeVisible();
    await expect(page.locator(".metric").first()).toBeVisible();
    await page.getByRole("button", { name: /More filters/ }).click();
    await page.getByLabel("Sector", { exact: false }).selectOption("Private");
    await page.getByRole("button", { name: "Apply filters" }).click();
    await expect(page.locator(".metric strong").first()).toHaveText(
      expected.postings.toLocaleString("en-US"),
    );
  });
  test.skip(
    !live,
    "Requires an indexed research database and reviewed Phase 6 artifact",
  );
  test("research sample matches API and filters reset", async ({
    page,
    request,
  }) => {
    const response = await request.get(
      "/api/v1/analytics/workspace?dataset=federal-1560-2024-25",
    );
    const d = await response.json();
    expect(d.is_synthetic).toBe(false);
    await page.goto("/");
    await expect(page.locator(".metric strong").first()).toHaveText(
      String(d.postings),
    );
    await page.getByLabel("Time grouping").selectOption("Quarterly");
    await expect(page.locator(".plot")).toContainText("Q1");
    await page
      .getByLabel("Occupation", { exact: true })
      .selectOption("AI Engineer");
    await page.getByText("Reset filters").click();
    await expect(page.locator(".metric").first()).toBeVisible();
    const download = page.waitForEvent("download");
    await page.getByRole("button", { name: /Export/ }).click();
    expect((await download).suggestedFilename()).toContain("research");
  });
  test("career forms and real citations", async ({ page }) => {
    await page.goto("/copilot");
    await page.getByText("Demand for Python").click();
    await expect(page.locator(".citation").first()).toHaveAttribute(
      "href",
      /usajobs.gov/,
    );
    await page.goto("/resume");
    await page
      .getByLabel("Or paste resume text")
      .fill("Skills in Python, SQL and natural language processing");
    await page.getByText("Find matching jobs").click();
    await expect(page.getByText(/Matched ·/).first()).toBeVisible({
      timeout: 35000,
    });
    await page.goto("/predictor");
    await page.getByText("Estimate midpoint").click();
    await expect(page.getByText("SHAP contributions")).toBeVisible({
      timeout: 35000,
    });
  });
  test("upload a fictional PDF and show linked matches", async ({ page }) => {
    await page.setContent(
      "<p>Experience in Python and SQL for five years.</p>",
    );
    const buffer = await page.pdf();
    await page.goto("/resume");
    await page.getByLabel("Upload resume").setInputFiles({
      name: "fixture.pdf",
      mimeType: "application/pdf",
      buffer,
    });
    await page.getByText("Find matching jobs").click();
    await expect(page.getByText(/Skills found ·/)).toContainText("Python", {
      timeout: 30000,
    });
    await expect(
      page.locator('main a[href^="https://www.usajobs.gov/job/"]').first(),
    ).toBeVisible();
  });
  test("all routes fit mobile and support table controls", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    for (const route of [
      "",
      "geography",
      "skills",
      "salaries",
      "inflation",
      "roles",
      "predictor",
      "jobs",
      "resume",
      "copilot",
      "research",
    ]) {
      await page.goto("/" + route);
      await expect(page.locator("main .card").first()).toBeVisible();
      await expect(page.locator(".skeleton")).toHaveCount(0);
      await expect(page.locator("main [role=alert]")).toHaveCount(0);
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
        route,
      ).toBeLessThanOrEqual(390);
      if (route === "jobs") {
        await page.getByLabel("Search jobs").fill("Python");
        await page.getByRole("button", { name: "Posted" }).click();
        await expect(page.locator("tbody a").first()).toHaveAttribute(
          "href",
          /usajobs.gov/,
        );
      }
      if (route === "inflation")
        await expect(
          page.getByText(/Insufficient evidence for skill inflation/),
        ).toBeVisible();
    }
  });
});
