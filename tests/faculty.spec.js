import { test, expect } from "@playwright/test";
test("Faculty import, validation and section switch", async ({ page: p }) => {
  await p.goto("/");
  await p.locator("[name=email]").fill("faculty@example.test");
  await p.locator("#pwd").fill("test-faculty-only");
  const click = (name) =>
    p.getByRole("button", { name, exact: true }).click({ timeout: 7000 });
  await click("Sign in");
  await click("Import Data");
  const file = {
    name: "grades.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(
      "reg,name,section,code,subject,CIA 1,CIA 1 max,SEM,SEM max\nB001,Test Student,B,CS,Algorithms,32,40,75,100",
    ),
  };
  const preview = async () => {
    await p.locator("input[type=file]").setInputFiles(file);
    await click("Preview records");
  };
  await preview();
  await p.screenshot({
    path: test.info().outputPath("import.png"),
    fullPage: true,
  });
  await click("Confirm Import");
  await expect(p.locator(".r1 strong")).toHaveText("77.5%");
  await p.getByLabel("Section", { exact: true }).selectOption("C");
  await expect(p.locator(".metric strong").first()).toHaveText("0");
  await p.getByLabel("Section", { exact: true }).selectOption("B");
  await click("View Class");
  await expect(p.locator("tbody")).toContainText("B001");
  await click("Import Data");
  await preview();
  await expect(p.getByRole("alert")).toContainText("Duplicate CIA 1");
  await expect(p.getByText("Confirm Import")).toBeDisabled();
  await click("Logout");
  await expect(p.locator("#pwd")).toBeVisible();
});
