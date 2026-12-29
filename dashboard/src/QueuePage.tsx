import { fetchQueue, type QueueEntry, type Status } from "./api";
import { DECISION_LABELS, money, STATUS_LABELS, words } from "./format";
import { Notice } from "./Notice";
import { StatusBadge } from "./StatusBadge";
import { POLL_MS, useApi } from "./useApi";

const STATUSES: Status[] = [
  "waiting",
  "in_progress",
  "waiting_for_sign_off",
  "decided",
];

/** One bar for the whole queue, split by where the claims stand. */
function QueueSummary({ queue }: Readonly<{ queue: QueueEntry[] }>) {
  const counts = STATUSES.map((status) => ({
    status,
    count: queue.filter((claim) => claim.status === status).length,
  }));
  return (
    <section className="summary" aria-label="Where the queue stands">
      <div className="bar" aria-hidden="true">
        {counts.map(({ status, count }) => (
          <span key={status} className={status} style={{ flexGrow: count }} />
        ))}
      </div>
      <ul>
        {counts.map(({ status, count }) => (
          <li key={status} className={status}>
            <strong>{count}</strong> {STATUS_LABELS[status]}
          </li>
        ))}
      </ul>
    </section>
  );
}

export function QueuePage() {
  const { data: queue, failed } = useApi(fetchQueue, POLL_MS);
  if (!queue) return <Notice failed={failed} />;

  return (
    <>
      <h1>Claims queue</h1>
      {failed && <Notice failed />}
      <QueueSummary queue={queue} />
      <div className="panel scroll">
        <table className="queue">
          <thead>
            <tr>
              <th>Claim</th>
              <th>Customer</th>
              <th>Type</th>
              <th>Summary</th>
              <th className="number">Claimed</th>
              <th>Decision</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {queue.map((claim) => (
              <tr key={claim.claim_id}>
                <td className="mono">
                  <a href={`#/claims/${claim.claim_id}`}>{claim.claim_id}</a>
                </td>
                <td>{claim.customer_name}</td>
                <td>{words(claim.claim_type)}</td>
                <td>{claim.summary}</td>
                <td className="number mono">{money(claim.amount_claimed)}</td>
                <td>{claim.decision && DECISION_LABELS[claim.decision]}</td>
                <td>
                  <StatusBadge status={claim.status} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
