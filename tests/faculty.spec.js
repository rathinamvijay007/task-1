import { test, expect } from "@playwright/test";
const click = (p, name) =>
  p.getByRole("button", { name, exact: true }).click({ timeout: 6500 });
async function start(p) {
  await p.goto("/");
  await click(p, "Demo Login");
  await p.getByText("Rahul Krishna", { exact: true }).click();
}
import { execFileSync } from "node:child_process";
test("manual and file entries", async ({ page: p }) => {
  await start(p);
  await click(p, "Analyze Marks");
  await click(p, "Analyze Current Data");
  await p.locator("[name=date0]").fill("2026-12-20");
  await p.locator("[name=score0]").fill("70");
  await click(p, "Preview records");
  await click(p, "Confirm and analyze");
  for (const [type, n] of [
    ["CSV", 4],
    ["Excel", 5],
  ]) {
    await expect(
      p.getByRole("heading", { name: "Statistical Analysis" }),
    ).toBeVisible();
    await click(p, "← Analyze Marks");
    await click(p, "Analyze Current Data");
    await click(p, type + " Upload");
    const buffer =
      n === 4
        ? Buffer.from(
            "reg,name,code,subject,exam,score,maximum\\nCSE007,Rahul Krishna,CS301,Data Structures,4,71,100".replace(
              "\\n",
              "\n",
            ),
          )
        : execFileSync(
            process.platform === "win32"
              ? ".venv\\Scripts\\python.exe"
              : "python",
            [
              "-c",
              'import openpyxl,io,sys;w=openpyxl.Workbook();w.active.append("reg name code subject exam score maximum".split());w.active.append(["CSE007","Rahul Krishna","CS301","Data Structures",5,72,100]);b=io.BytesIO();w.save(b);sys.stdout.buffer.write(b.getvalue())',
            ],
          );
    await p
      .locator("input[type=file]")
      .setInputFiles({
        name: n === 4 ? "a.csv" : "a.xlsx",
        mimeType: "application/octet-stream",
        buffer,
      });
    await click(p, "Preview and validate");
    await click(p, "Confirm Import and Analyse");
  }
  await expect(
    p.getByText("Internal 5", { exact: true }).first(),
  ).toBeVisible();
});
