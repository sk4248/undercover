// What the customer sent in, and the policy behind it.

import type { Claim, Policy } from "./api";
import { day, money, words } from "./format";

function Story({ claim }: Readonly<{ claim: Claim }>) {
  return (
    <figure className="story">
      <blockquote>{claim.story}</blockquote>
      <figcaption>
        {claim.customer_name}, filed {day(claim.submitted_on)}
      </figcaption>
    </figure>
  );
}

function Items({ claim }: Readonly<{ claim: Claim }>) {
  return (
    <section className="panel">
      <h2>Items claimed</h2>
      <table>
        <tbody>
          {claim.items.map((item) => (
            <tr key={item.description}>
              <td>{item.description}</td>
              <td className="soft">{words(item.category)}</td>
              <td className="number mono">{money(item.amount)}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr>
            <th colSpan={2}>Total claimed</th>
            <td className="number mono">{money(claim.amount_claimed)}</td>
          </tr>
        </tfoot>
      </table>
    </section>
  );
}

function Documents({ claim }: Readonly<{ claim: Claim }>) {
  return (
    <section className="panel">
      <h2>Documents</h2>
      {claim.documents.map((document) => (
        <article key={document.name}>
          <h3>{document.name}</h3>
          <p>{document.content}</p>
        </article>
      ))}
    </section>
  );
}

function PolicyDetails({ policy }: Readonly<{ policy: Policy }>) {
  const { trip } = policy;
  const addOns = policy.add_ons.map((addOn) => addOn.name).join(", ");
  return (
    <section className="panel">
      <h2>Policy</h2>
      <dl>
        <dt>Plan</dt>
        <dd>{policy.plan.name}</dd>
        <dt>Add-ons</dt>
        <dd>{addOns || "None"}</dd>
        <dt>Trip</dt>
        <dd>
          {trip.destination}, {day(trip.departs_on)} to {day(trip.returns_on)}
        </dd>
        <dt>Trip cost</dt>
        <dd className="mono">{money(trip.trip_cost)}</dd>
        <dt>Travelers</dt>
        <dd>{policy.travelers.join(", ")}</dd>
        <dt>Bought</dt>
        <dd>
          {day(policy.purchased_on)}, {policy.sold_through}
        </dd>
      </dl>
    </section>
  );
}

export function ClaimRecord({
  claim,
  policy,
}: Readonly<{
  claim: Claim;
  policy: Policy | undefined;
}>) {
  return (
    <div className="column">
      <Story claim={claim} />
      <Items claim={claim} />
      <Documents claim={claim} />
      {policy && <PolicyDetails policy={policy} />}
    </div>
  );
}
