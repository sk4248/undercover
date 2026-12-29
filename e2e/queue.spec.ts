import { expect, test } from "@playwright/test";

test("the queue lists every claim and opens one", async ({ page }) => {
  await page.goto("/");
  // 25 claims and the heading row
  await expect(page.getByRole("row")).toHaveCount(26);

  await page.getByRole("link", { name: "CLM-1001" }).click();

  await expect(
    page.getByRole("heading", { name: /Flight home canceled/ }),
  ).toBeVisible();
  await expect(page.getByText("UnderCover Premium")).toBeVisible();
});
