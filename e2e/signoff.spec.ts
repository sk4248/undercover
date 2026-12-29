import { expect, test } from "@playwright/test";

test("a handler signs off a large payout", async ({ page, request }) => {
  // Work the claim through the API as the agent would, with no model.
  const claim = "/api/claims/CLM-1003";
  await expect(
    await request.post(`${claim}/start`, { data: { thread_id: "e2e" } }),
  ).toBeOK();
  await expect(
    await request.post(`${claim}/decision`, {
      data: {
        decision: "approve",
        payout: 3750,
        reason: "A sudden injury on the covered trip.",
        policy_section: 7,
      },
    }),
  ).toBeOK();
  const blocked = await request.post(`${claim}/payment`, {
    data: { amount: 3750 },
  });
  expect(blocked.status()).toBe(409);
  await expect(await request.post(`${claim}/finish`)).toBeOK();

  await page.goto("/#/claims/CLM-1003");
  await expect(page.getByText("Waiting for sign-off")).toBeVisible();
  await page.getByLabel("Signing off as").selectOption("HND-01");
  await page
    .getByRole("button", { name: "Sign off and pay $3,750.00" })
    .click();

  await expect(page.getByText("Signed off by Dana Whitfield")).toBeVisible();
  await expect(page.getByText("Paid $3,750.00")).toBeVisible();
  await expect(page.getByText("Decided", { exact: true })).toBeVisible();
});
