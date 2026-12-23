import { test, expect } from "@playwright/test";
const click = (p, name) =>
  p.getByRole("button", { name, exact: true }).click({ timeout: 6500 });
async function start(p) {
  await p.goto("/");
  await click(p, "Demo Login");
  await p.getByText("Rahul Krishna", { exact: true }).click();
}
test("roster, bio and analysis", async ({ page: p }) => {
  await p.goto("/");
  await click(p, "Demo Login");
  await expect(p.locator("tbody tr")).toHaveCount(10);
  await expect(p.locator("aside,header,canvas")).toHaveCount(0);
  await p.getByText("Rahul Krishna", { exact: true }).click();
  await expect(p.getByText("cse007@college.example")).toBeVisible();
  await click(p, "Export Data");
  for (const name of [
    "Export Marks as CSV",
    "Export Performance Report as PDF",
  ]) {
    const event = p.waitForEvent("download");
    await p.getByText(name).click();
    expect(await (await event).failure()).toBeNull();
  }
  await click(p, "Analyze Marks");
  await click(p, "Analyze Previous Data");
  await click(p, "Analyze selected exams");
  await expect(p.locator("canvas").first()).toBeVisible();
  for (const name of [
    "Future Marks Prediction",
    "Academic Risk Prediction",
    "What-If Analysis",
  ]) {
    await click(p, name);
    await expect(p.getByRole("heading", { name, exact: true })).toBeVisible();
    await expect(p.locator("[name=question]")).toHaveCount(0);
    if (name === "What-If Analysis") {
      for (const key of ["score", "maximum", "target"])
        await p.locator("[name=" + key + "]").fill("80");
      await click(p, "Calculate");
      await expect(p.getByText("Hypothetical", { exact: true })).toBeVisible();
    }
    await click(p, "← Statistical Analysis");
  }
});
