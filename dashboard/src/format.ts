import type { DecisionKind, Status } from "./api";

export const STATUS_LABELS: Record<Status, string> = {
  waiting: "Waiting",
  in_progress: "In progress",
  waiting_for_sign_off: "Waiting for sign-off",
  decided: "Decided",
};

export const DECISION_LABELS: Record<DecisionKind, string> = {
  approve: "Approved",
  decline: "Declined",
  refer: "Referred",
};

const dollars = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
});

export const money = (amount: number) => dollars.format(amount);

/** "2026-06-18" as "Jun 18, 2026". */
export const day = (iso: string) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });

export const time = (iso: string) => new Date(iso).toLocaleTimeString("en-US");

/** "trip_delay" as "Trip delay". */
export function words(code: string) {
  const text = code.replaceAll("_", " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** The title of a numbered section of the policy wording. */
export function sectionTitle(wording: string, section: number) {
  const heading = `## ${String(section)}. `;
  const line = wording.split("\n").find((text) => text.startsWith(heading));
  return line?.slice(heading.length).trim();
}
