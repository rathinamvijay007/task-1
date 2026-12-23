import { test, expect } from "@playwright/test";
test("no session and invalid credentials", async ({ page }) => {
  await page.goto("/");
  expect((await page.request.get("/api/1/roster")).status()).toBe(401);
  await page.locator("[name=email]").fill("invalid@example.test");
  await page.locator("#pwd").fill("invalid");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("alert")).toBeVisible();
});
