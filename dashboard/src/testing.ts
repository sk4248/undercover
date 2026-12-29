// A stand-in backend and sample records for the unit tests.

import { vi } from "vitest";
import type { Claim, Handler, Policy, QueueEntry, Step } from "./api";

export const CLAIM_PATH = "/api/claims/CLM-1001";

export const queue: QueueEntry[] = [
  {
    claim_id: "CLM-1001",
    customer_name: "Maya Patel",
    claim_type: "trip_delay",
    summary: "Flight home canceled",
    amount_claimed: 420,
    status: "decided",
    decision: "approve",
  },
  {
    claim_id: "CLM-1002",
    customer_name: "Tom Becker",
    claim_type: "baggage",
    summary: "Suitcase lost",
    amount_claimed: 1150,
    status: "waiting",
    decision: null,
  },
];

const record: Claim = {
  claim_id: "CLM-1001",
  customer_name: "Maya Patel",
  claim_type: "trip_delay",
  summary: "Flight home canceled",
  amount_claimed: 420,
  status: "decided",
  submitted_on: "2026-06-24",
  incident_date: "2026-06-18",
  incident_location: "Rome, Italy",
  story: "My flight home from Rome was canceled.",
  items: [
    {
      description: "Airport hotel, one night",
      category: "accommodation",
      amount: 420,
    },
  ],
  documents: [
    { name: "Hotel receipt", type: "receipt", content: "Total paid: $420.00" },
  ],
  decision: {
    decision: "approve",
    payout: 420,
    reason: "The airline canceled the flight.",
    policy_section: 3,
  },
  sign_off: null,
  payment: { amount: 420 },
};

const policy: Policy = {
  plan: { name: "UnderCover Premium" },
  add_ons: [],
  purchased_on: "2026-04-22",
  sold_through: "Meridian Air checkout",
  trip: {
    destination: "Rome, Italy",
    departs_on: "2026-06-10",
    returns_on: "2026-06-18",
    trip_cost: 3100,
  },
  travelers: ["Maya Patel"],
};

const handlers: Handler[] = [
  {
    handler_id: "HND-01",
    name: "Dana Whitfield",
    can_approve_over_limit: true,
  },
  { handler_id: "HND-09", name: "Trainee", can_approve_over_limit: false },
];

const steps: Step[] = [
  {
    step_id: 1,
    kind: "action",
    text: "Reading the claim",
    created_at: "2026-12-29T12:00:00+00:00",
  },
];

/** Answers for the claim page, with any of the claim's fields changed. */
export const claim = (changes: Partial<Claim> = {}) => ({
  [CLAIM_PATH]: { ...record, ...changes },
  [`${CLAIM_PATH}/policy`]: policy,
  [`${CLAIM_PATH}/steps`]: steps,
  "/api/policy-wording": { text: "## 3. Trip Delay\n" },
  "/api/handlers": handlers,
});

/** Replace fetch with one that answers from `answers`, or with a 404. */
export function stubBackend(answers: Record<string, unknown>) {
  const fetch = vi.fn<(path: string, init?: RequestInit) => Promise<Response>>(
    (path) =>
      Promise.resolve(
        answers[path] === undefined
          ? new Response("", { status: 404 })
          : new Response(JSON.stringify(answers[path])),
      ),
  );
  vi.stubGlobal("fetch", fetch);
  return fetch;
}
