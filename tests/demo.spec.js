import { test, expect } from "@playwright/test";
for (const [width, height] of [
  [1366, 768],
  [1536, 864],
  [1280, 720],
]) {
  test(
    "Teacher dashboard, scores and forecast at " + width,
    async ({ page: p }, info) => {
      const errors = [];
      p.on("pageerror", (e) => errors.push(e.message));
      p.on("console", (m) => {
        if (m.type() === "error") errors.push(m.text());
      });
      await p.setViewportSize({ width, height });
      const click = (name) =>
        p.getByRole("button", { name, exact: true }).click({ timeout: 7000 });
      await p.goto("/");
      await click("Demo Login");
      await expect(p.locator(".metric strong").first()).toHaveText("10");
      await expect(p.locator(".plotPanel canvas")).toHaveCount(5);
      await p.waitForTimeout(500);
      await p.screenshot({ path: info.outputPath("dashboard.png") });
      const fits = async () =>
        expect(
          await p.evaluate(() => document.documentElement.scrollWidth),
        ).toBeLessThanOrEqual(width);
      await fits();
      await expect(p.locator(".step").first()).toBeInViewport({ ratio: 1 });
      await expect(p.locator("nav")).toBeVisible();
      await expect(p.locator("button:not(.specular)")).toHaveCount(0);
      await expect(p.getByRole("button", { name: "View Class" })).toHaveCSS(
        "border-radius",
        "18px",
      );
      const card = p.locator(".magic-bento__card").first();
      await expect(card).toHaveCSS("border-radius", "20px");
      await card.hover();
      const intensity = (key) =>
        card.evaluate((el, k) => Number(el.style.getPropertyValue(k)), key);
      await expect.poll(() => intensity("--mb-hot")).toBeGreaterThan(0);
      await card.click();
      await expect.poll(() => intensity("--mb-wa")).toBeGreaterThan(0);
      await p.locator(".r1").click();
      await expect(p.getByText("cse008@college.example")).toBeVisible();
      const badge = p.locator(".lanyard canvas");
      await expect(badge).toBeVisible();
      if (width === 1366) {
        await p.waitForTimeout(2200);
        await p.screenshot({ path: info.outputPath("badge.png") });
        await badge.click();
        await p.waitForTimeout(1200);
        await p.screenshot({ path: info.outputPath("reverse.png") });
      }
      await click("View Scores");
      await expect(p.locator("tbody tr")).toHaveCount(6);
      await expect(p.locator(".plotPanel canvas")).toHaveCount(2);
      await fits();
      if (width === 1366)
        await p.screenshot({
          path: info.outputPath("scores.png"),
          fullPage: true,
        });
      await click("Predict Marks");
      await expect(p.getByText("Upcoming SEM prediction")).toBeVisible();
      await expect(p.locator(".plotPanel canvas")).toHaveCount(1);
      await fits();
      await p.screenshot({ path: info.outputPath("prediction.png") });
      await click("Back to Class");
      await expect(p.locator("tbody tr")).toHaveCount(10);
      await expect(p.locator("th")).toHaveCount(3);
      if (width === 1366)
        await p.screenshot({ path: info.outputPath("roster.png") });
      await fits();
      await p.getByLabel("Section", { exact: true }).selectOption("B");
      await expect(p.getByText("No students found")).toBeVisible();
      await p.getByLabel("Section", { exact: true }).selectOption("A");
      await p.getByRole("searchbox").fill("cse007");
      await expect(p.locator("tbody tr")).toHaveCount(1);
      await p.locator("tbody tr").click();
      await expect(p.getByText("Rahul Krishna")).toBeVisible();
      for (const name of ["CSV", "Excel"]) {
        await click("Export Data");
        const file = p.waitForEvent("download");
        await p.getByText("Export " + name).click();
        expect(await (await file).failure()).toBeNull();
      }
      await click("Back to Class");
      await click("Back to Dashboard");
      await expect(p.getByLabel("Section", { exact: true })).toHaveValue("A");
      expect(errors).toEqual([]);
    },
  );
}
