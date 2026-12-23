import { test, expect } from "@playwright/test";
test("academic chat uses class and profile context", async ({ page: p }) => {
  await p.goto("/");
  await p.getByText("Demo Login").click();
  await p.getByText("Academic Chatbot", { exact: true }).click();
  await p.getByText("Who are the top three scorers?").click();
  await expect(p.locator(".messages")).toContainText("Nisha Devi");
  const frame = p.locator(".chatFrame");
  await expect(frame).toHaveCSS("border-radius", "24px");
  await expect(frame.locator("> canvas")).toHaveCSS("pointer-events", "none");
  await expect(frame.locator("> canvas")).toBeVisible();
  await p.waitForTimeout(850);
  await p.screenshot({ path: test.info().outputPath("chat.png") });
  await p.getByPlaceholder("Ask an academic question").fill("Suggest a movie");
  await p.getByLabel("Send", { exact: true }).click();
  await expect(p.locator(".messages")).toContainText(
    "only assist with academic",
  );
  await p.getByLabel("Minimize").click();
  await expect(frame).toHaveCount(0);
  await p.locator(".r1").click();
  await p.getByText("View Scores").click();
  await p.getByLabel("Open academic chatbot").click();
  await p.getByText("Predict my student's marks").click();
  await expect(p.locator(".messages")).toContainText("Predicted SEM");
});
