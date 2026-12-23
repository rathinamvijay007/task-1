import { test, expect } from "@playwright/test";
const click = (p, name) =>
  p.getByRole("button", { name, exact: true }).click({ timeout: 6500 });
async function start(p) {
  await p.goto("/");
  await click(p, "Demo Login");
  await p.getByText("Rahul Krishna", { exact: true }).click();
}
test("chat is scoped and on demand", async ({ page: p }) => {
  let calls = 0;
  await p.route("**/1/chat", (r) => {
    calls++;
    return r.fulfill({
      json: {
        answer: "Review the selected results.",
        evidence: [],
        thread: "x",
      },
    });
  });
  await start(p);
  await expect(p.locator("[name=question]")).toHaveCount(0);
  await click(p, "Analyze Marks");
  await click(p, "Analyze Previous Data");
  await click(p, "Analyze selected exams");
  await p.locator("[name=question]").fill("Explain the trend");
  expect(calls).toBe(0);
  await click(p, "Send");
  await expect(p.getByText("Review the selected results.")).toBeVisible();
  expect(calls).toBe(1);
});
