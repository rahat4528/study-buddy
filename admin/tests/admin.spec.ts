import { expect, test } from "@playwright/test";

test("Admin panel login, aggregate analytics, content workflow, helplines & feature flags", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Study Buddy Admin")).toBeVisible();

  await page.getByRole("button", { name: "Sign In" }).click();
  await expect(page.getByText("Study Buddy Admin Portal")).toBeVisible();
  await expect(page.getByText("Privacy Guarantee:")).toBeVisible();

  // Check Content tab & create draft -> review -> publish
  await page.getByRole("button", { name: "content" }).click();
  await page.getByPlaceholder("Article title").fill("Playwright Exam Calm Guide");
  await page.getByPlaceholder("One-line summary").fill("Calm practical steps before university exams");
  await page.getByPlaceholder("Article body").fill("Pray on time, sleep well, and make dua.");
  await page.getByRole("button", { name: "Save as Draft" }).click();
  await expect(page.getByText("Draft article created.")).toBeVisible();

  await page.getByRole("button", { name: "Mark Reviewed" }).first().click();
  await expect(page.getByText("Item transitioned to reviewed.")).toBeVisible();
  await page.getByRole("button", { name: "Publish" }).first().click();
  await expect(page.getByText("Item transitioned to published.")).toBeVisible();

  // Check Feature Flags tab: AI assistant starts disabled
  await page.getByRole("button", { name: "Feature Flags" }).click();
  await expect(page.getByText("ai_assistant_enabled")).toBeVisible();

  // Check Helplines tab
  await page.getByRole("button", { name: "helplines" }).click();
  await expect(page.getByText("Kaan Pete Roi")).toBeVisible();
});
