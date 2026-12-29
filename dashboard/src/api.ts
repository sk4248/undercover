// The shapes the backend returns, and the calls that fetch them.

export type Status =
  "waiting" | "in_progress" | "waiting_for_sign_off" | "decided";

export type DecisionKind = "approve" | "decline" | "refer";

interface ClaimSummary {
  claim_id: string;
  customer_name: string;
  claim_type: string;
  summary: string;
  amount_claimed: number;
  status: Status;
}

export interface QueueEntry extends ClaimSummary {
  decision: DecisionKind | null;
}

export interface Claim extends ClaimSummary {
  submitted_on: string;
  incident_date: string;
  incident_location: string;
  story: string;
  items: { description: string; category: string; amount: number }[];
  documents: { name: string; type: string; content: string }[];
  decision: {
    decision: DecisionKind;
    payout: number;
    reason: string;
    policy_section: number;
  } | null;
  sign_off: { handler_name: string } | null;
  payment: { amount: number } | null;
}

export interface Policy {
  plan: { name: string };
  add_ons: { name: string }[];
  purchased_on: string;
  sold_through: string;
  trip: {
    destination: string;
    departs_on: string;
    returns_on: string;
    trip_cost: number;
  };
  travelers: string[];
}

export interface Handler {
  handler_id: string;
  name: string;
  can_approve_over_limit: boolean;
}

export interface Step {
  step_id: number;
  kind: "action" | "result" | "message";
  text: string;
  created_at: string;
}

async function getJson(path: string): Promise<unknown> {
  const response = await fetch(path);
  if (!response.ok)
    throw new Error(`${path} returned ${String(response.status)}`);
  return response.json();
}

export const fetchQueue = () => getJson("/api/claims") as Promise<QueueEntry[]>;

export const fetchClaim = (id: string) =>
  getJson(`/api/claims/${id}`) as Promise<Claim>;

export const fetchPolicy = (id: string) =>
  getJson(`/api/claims/${id}/policy`) as Promise<Policy>;

export const fetchSteps = (id: string) =>
  getJson(`/api/claims/${id}/steps`) as Promise<Step[]>;

export const fetchWording = () =>
  getJson("/api/policy-wording") as Promise<{ text: string }>;

export const fetchHandlers = () =>
  getJson("/api/handlers") as Promise<Handler[]>;

export const fetchInstructions = () =>
  getJson("/api/agent-instructions") as Promise<{ text: string }>;

/** Sign off a claim's payout as a handler, or throw the backend's reason. */
export async function signOff(id: string, handlerId: string) {
  const response = await fetch(`/api/claims/${id}/sign-off`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ handler_id: handlerId }),
  });
  if (!response.ok) {
    const { detail } = (await response.json()) as { detail: string };
    throw new Error(detail);
  }
}
