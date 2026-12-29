import { useCallback } from "react";
import { fetchClaim, fetchPolicy, fetchSteps, fetchWording } from "./api";
import { ClaimRecord } from "./ClaimRecord";
import { DecisionPanel } from "./DecisionPanel";
import { day, words } from "./format";
import { Notice } from "./Notice";
import { StatusBadge } from "./StatusBadge";
import { Steps } from "./Steps";
import { POLL_MS, useApi } from "./useApi";

export function ClaimPage({ claimId }: Readonly<{ claimId: string }>) {
  const claim = useApi(
    useCallback(() => fetchClaim(claimId), [claimId]),
    POLL_MS,
  );
  const steps = useApi(
    useCallback(() => fetchSteps(claimId), [claimId]),
    POLL_MS,
  );
  const policy = useApi(useCallback(() => fetchPolicy(claimId), [claimId]));
  const wording = useApi(fetchWording);
  if (!claim.data) return <Notice failed={claim.failed} />;

  const { data } = claim;
  return (
    <>
      <a href="#/">Back to the queue</a>
      {claim.failed && <Notice failed />}
      <header className="claim-head">
        <h1>{data.summary}</h1>
        <p>
          <span className="mono">{data.claim_id}</span>
          <span>{data.customer_name}</span>
          <span>{words(data.claim_type)}</span>
          <span>
            {day(data.incident_date)} in {data.incident_location}
          </span>
          <StatusBadge status={data.status} />
        </p>
      </header>
      <div className="claim">
        <ClaimRecord claim={data} policy={policy.data} />
        <div className="column work">
          <DecisionPanel claim={data} wording={wording.data?.text ?? ""} />
          <Steps steps={steps.data ?? []} />
        </div>
      </div>
    </>
  );
}
