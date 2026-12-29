import type { Claim } from "./api";
import { DECISION_LABELS, money, sectionTitle } from "./format";
import { SignOff } from "./SignOff";

function paymentLine(claim: Claim) {
  if (claim.payment) return `Paid ${money(claim.payment.amount)}`;
  if (claim.decision?.decision !== "approve") return "No payment";
  if (claim.status === "waiting_for_sign_off")
    return "Not paid. Waiting for a handler to sign off.";
  return "Not paid yet";
}

function NoDecision({ claim }: Readonly<{ claim: Claim }>) {
  return (
    <section className="panel">
      <h2>Decision</h2>
      {claim.status === "in_progress" ? (
        <p>The agent is working on this claim.</p>
      ) : (
        <p>
          Not decided yet. To have the agent work it, run{" "}
          <code>uv run -m agent {claim.claim_id}</code>
        </p>
      )}
    </section>
  );
}

export function DecisionPanel({
  claim,
  wording,
}: Readonly<{
  claim: Claim;
  wording: string;
}>) {
  const { decision, sign_off: signedOff } = claim;
  if (!decision) return <NoDecision claim={claim} />;

  const title = sectionTitle(wording, decision.policy_section);
  return (
    <section className={`panel decision ${decision.decision}`}>
      <h2>Decision</h2>
      <p className="verdict">
        {DECISION_LABELS[decision.decision]}
        {decision.decision === "approve" && (
          <span className="mono"> {money(decision.payout)}</span>
        )}
      </p>
      <p>{decision.reason}</p>
      <p className="soft">
        Policy wording section {decision.policy_section}
        {title && `: ${title}`}
      </p>
      <p className="payment">{paymentLine(claim)}</p>
      {signedOff && <p>Signed off by {signedOff.handler_name}</p>}
      {claim.status === "waiting_for_sign_off" && (
        <SignOff claimId={claim.claim_id} payout={decision.payout} />
      )}
    </section>
  );
}
