import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";
import { claim, CLAIM_PATH, queue, stubBackend } from "./testing";

beforeEach(() => {
  window.location.hash = "";
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("the queue", () => {
  it("lists each claim with where it stands", async () => {
    stubBackend({ "/api/claims": queue });
    render(<App />);

    expect(await screen.findByText("CLM-1001")).toBeDefined();
    expect(screen.getByText("$1,150.00")).toBeDefined();
    expect(screen.getByText("Approved")).toBeDefined();
    expect(screen.getAllByRole("row")).toHaveLength(3);
  });

  it("says when the backend does not answer", async () => {
    stubBackend({});
    render(<App />);

    expect(await screen.findByRole("alert")).toBeDefined();
  });

  it("asks again and shows what changed", async () => {
    const answers = { "/api/claims": queue };
    stubBackend(answers);
    render(<App />);
    await screen.findByText("CLM-1001");

    answers["/api/claims"] = [{ ...queue[0], status: "in_progress" }];
    const changed = await screen.findByRole(
      "cell",
      { name: "In progress" },
      { timeout: 4000 },
    );

    expect(changed).toBeDefined();
  });
});

describe("a claim", () => {
  const open = () => {
    window.location.hash = "#/claims/CLM-1001";
    render(<App />);
  };

  it("shows the claim in full with the decision and the steps", async () => {
    stubBackend(claim());
    open();

    expect(await screen.findByText(/My flight home/)).toBeDefined();
    expect(screen.getByText("Airport hotel, one night")).toBeDefined();
    expect(screen.getByText("Hotel receipt")).toBeDefined();
    expect(await screen.findByText("UnderCover Premium")).toBeDefined();
    expect(screen.getByText("Approved")).toBeDefined();
    expect(screen.getByText("The airline canceled the flight.")).toBeDefined();
    expect(await screen.findByText(/section 3: Trip Delay/)).toBeDefined();
    expect(screen.getByText("Paid $420.00")).toBeDefined();
    expect(await screen.findByText("Reading the claim")).toBeDefined();
  });

  it("says how to have a waiting claim worked", async () => {
    stubBackend(claim({ status: "waiting", decision: null, payment: null }));
    open();

    expect(await screen.findByText("uv run -m agent CLM-1001")).toBeDefined();
  });

  it("says that the agent is working on it", async () => {
    stubBackend(
      claim({ status: "in_progress", decision: null, payment: null }),
    );
    open();

    expect(await screen.findByText(/agent is working/)).toBeDefined();
  });

  it("shows a payout that is waiting for sign-off", async () => {
    stubBackend(claim({ status: "waiting_for_sign_off", payment: null }));
    open();

    expect(await screen.findByText(/Waiting for a handler/)).toBeDefined();
  });

  it("says when there is no payment", async () => {
    stubBackend(
      claim({
        decision: {
          decision: "decline",
          payout: 0,
          reason: "Not covered.",
          policy_section: 9,
        },
        payment: null,
      }),
    );
    open();

    expect(await screen.findByText("No payment")).toBeDefined();
  });

  it("says when the claim cannot be loaded", async () => {
    stubBackend({ [CLAIM_PATH]: undefined });
    open();

    expect(await screen.findByRole("alert")).toBeDefined();
  });
});
