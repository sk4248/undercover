# Plan: the claims pilot

Builds `docs/SPEC.md`: the UnderCover Agent works the claims queue, and handlers watch it and sign off large payouts on a dashboard.

## How it fits together

```
data/ --seeds--> backend (FastAPI, SQLite) <--/api, polled-- dashboard (React)
                          ^
                          | HTTP only
                 agent (uv run -m agent) --> model on OpenRouter
```

A claim moves through four statuses:

| Status | Meaning | Moves on when |
|---|---|---|
| Waiting | Not worked yet | The agent starts it |
| In progress | The agent is working it | The agent's run finishes |
| Waiting for sign-off | Approved for more than $1,000, not paid | A handler signs off, which pays it |
| Decided | Declined, referred, or approved and paid | Final |

A run that ends without a decision puts the claim back to Waiting.

The backend refuses a payment unless all of these hold:

- The claim has an approval.
- The amount equals the approved payout.
- The claim has not been paid.
- A payout over $1,000 (from `data/company.json`) has a handler's sign-off. Exactly $1,000.00 needs none.

## Choices and why

1. **The block lives in the backend, not the prompt.** A model can ignore an instruction but not a refused request. A claim also takes only one decision, so the agent cannot lower a payout after a refusal and try again.
2. **The agent's tools are tied to one claim.** `read_claim`, `read_policy`, `read_claim_history`, `record_decision` and `pay_claim` take no claim id, so a run cannot touch another claim. There is no sign-off tool.
3. **Instructions and policy wording go in the system prompt**, fetched from the API at the start of a run. Every claim needs both and they are short, so tools would only add model calls.
4. **The agent always tries to pay what it approves**, and the backend decides. A refusal returns to the model as a message. If the model forgets to pay, the entry point pays at the end of the run, subject to the same checks.
5. **Signing off pays the claim** in one action, so no claim is left signed off and unpaid.
6. **The model sees only claim history from the customer record**, not the email, phone, address or date of birth.
7. **Refer means what the spec says:** the claim needs judgment or more information, such as a missing document. The agent does not get the claims manual.
8. **The dashboard polls every 2 seconds.** It is enough to show steps as they happen, without websockets.
9. **No new dependencies.** SQLite comes from the standard library, and page addresses use the URL hash.

## Limits of the pilot

- The agent works from the policy wording alone, so claims that turn on the claims manual may be decided differently from the handlers.
- With no sign-in, anyone who can reach the API can sign off. The block stops the agent because it has no sign-off tool.
- The spec asks for no way to refuse a sign-off or to act on a referred claim, so there is none.
- No scoring against the handlers' decisions. `data/evals/` stays unopened.

## Cost

A full queue on `openai/gpt-6-luna` should cost about 10 cents (an estimate, at $0.10 per million input tokens and $0.50 per million output). A full queue also takes over 100 model requests, more than a free model's daily allowance, so on `openrouter/free` work a few claims at a time.

## Phase 1: Records and reading

The backend seeds SQLite from `data/` on first start, and `uv run -m backend.reset` starts the queue again. Reading comes first because the agent and the dashboard both depend on it.

| Operation | Route |
|---|---|
| `list_claims` | `GET /api/claims` |
| `get_claim` | `GET /api/claims/{claim_id}` |
| `get_claim_policy` | `GET /api/claims/{claim_id}/policy` |
| `get_claim_history` | `GET /api/claims/{claim_id}/history` |
| `get_policy_wording` | `GET /api/policy-wording` |
| `list_handlers` | `GET /api/handlers` |

The queue is in the order of `data/claims.json`. The database path comes from `UNDERCOVER_DB`, so tests use their own.

- [x] `uv run pytest -q` passes, with a test of each operation and a 404 for an unknown claim id.
- [x] `uv run -m backend.reset` reports 25 claims, 50 policies and 49 customers.
- [x] `GET /api/claims` returns 25 claims, CLM-1001 first, all Waiting.
- [x] `GET /api/claims/CLM-1002/history` returns two earlier claims and no contact details or date of birth.
- [x] `GET /api/claims/CLM-1009/policy` returns the Premium limits and the Electronics Plus limit of $1,200.
- [x] A test of `/openapi.json` shows every operation has an `operationId` and a one-line description, and no input is optional.
- [x] `grep -rn evals backend agent dashboard/src` finds nothing.

## Phase 2: Decisions and payments

The rules that protect money, built and tested before any model can call them.

| Operation | Route | Takes |
|---|---|---|
| `start_claim` | `POST /api/claims/{claim_id}/start` | thread id |
| `add_claim_step` | `POST /api/claims/{claim_id}/steps` | thread id, kind, text |
| `list_claim_steps` | `GET /api/claims/{claim_id}/steps` | |
| `record_decision` | `POST /api/claims/{claim_id}/decision` | decision, payout, reason, policy section |
| `pay_claim` | `POST /api/claims/{claim_id}/payment` | amount |
| `finish_claim` | `POST /api/claims/{claim_id}/finish` | |
| `sign_off_claim` | `POST /api/claims/{claim_id}/sign-off` | handler id |

An approval needs a payout above zero and no more than the amount claimed. A decline or referral needs a payout of zero. The policy section is a number from 1 to 12.

- [x] Tests cover each refusal: paying with no decision, paying a declined or referred claim, a different amount, a second payment, over $1,000 without sign-off, a second decision, an unknown handler, and signing off a claim that is not waiting for it.
- [x] Tests show $1,000.00 pays without sign-off and $1,000.01 is refused.
- [x] Invalid payouts and policy sections return 422.
- [x] By API on CLM-1003: start, approve $3,750, pay (409, needs sign-off), finish (Waiting for sign-off), sign off as HND-01 (Decided, paid $3,750). Then reset.

## Phase 3: The agent

- `backend/instructions.md`, served by `get_agent_instructions` (`GET /api/agent-instructions`). It covers the order of work, when to approve, decline or refer, the payout steps from section 10 of the wording, a reason of two or three sentences with its section, and not retrying a refused payment. It is written from the spec and the wording, not tuned to particular claims.
- The five tools, and `run(claim_id, thread_id)`: start the claim, run `create_agent`, post each tool call and result as a step, and always finish the claim, even after an error. A limit of 30 graph steps stops a looping model.
- The command line: `uv run -m agent` for every waiting claim in order, `uv run -m agent CLM-1001` for one. Steps print as they happen.

The model works out the payout itself. The backend only checks that it is within bounds.

- [x] Stub-model tests: an approval within the limit ends Decided and paid; one over the limit ends Waiting for sign-off with no payment although the stub tries to pay; a skipped payment is made by the entry point.
- [x] Stub-model tests: a run with no decision, and a run where the model fails, both leave the claim Waiting.
- [x] Tests of the command line: all claims, one claim, and a claim that is not waiting.
- [x] Live: `uv run -m agent CLM-1001` prints its steps and records a decision, a reason and a policy section.
- [x] Live: `uv run -m agent CLM-1003` records a decision. If it approves more than $1,000, the claim is Waiting for sign-off and unpaid.
- [x] `GET /api/claims/CLM-1001/steps` lists the steps in order.

## Phase 4: Dashboard: the queue and a claim

- Queue page: claim, customer, type, summary, amount claimed, status and decision.
- Claim page: story, items, documents, policy, the decision with its reason, section and payment, and the agent's steps.
- The look from `docs/BRAND.md`, light and dark. The states are Sea Green, Marigold, Coral and Cerulean, in queue order.
- The hello-world end-to-end test becomes a queue test, running on its own ports and database so it never touches yours.

- [x] `npm run check:ts` passes, with vitest tests of both pages.
- [x] In the browser (Playwright MCP), the queue shows 25 claims, with money such as $1,150.00.
- [x] The CLM-1001 page shows everything listed above.
- [x] With the CLM-1002 page open, `uv run -m agent CLM-1002` shows In progress and new steps without a reload.
- [x] Screenshots in light and dark mode follow the brand.
- [x] `npm run e2e` passes while `npm run dev` is running, and leaves its database unchanged.

## Phase 5: Dashboard: sign-off and instructions

- On a claim waiting for sign-off: the payout, a list of handlers who can approve it, and "Sign off and pay".
- An instructions page, read only.

- [x] In the browser, signing off moves the claim to Decided and shows the amount paid and the handler's name.
- [x] No other claim shows the sign-off control.
- [x] The instructions page shows the text the API returns, with no editing.
- [x] vitest tests cover sign-off and the instructions page.

## Phase 6: The whole pilot

End-to-end tests, a live run of the full queue and `docs/STATUS.md`.

- [ ] An end-to-end test sets up an approval over $1,000 through the API (no model), signs it off in the dashboard and sees it Decided. Another opens the instructions.
- [ ] After a reset, `uv run -m agent` leaves no claim Waiting or In progress (running it again picks up any the model failed to decide).
- [ ] After that run, every approval over $1,000 is waiting for sign-off and unpaid, and every other approval is paid.
- [ ] `docs/STATUS.md` says what is built and lists `npm run dev`, both agent commands, the reset and `npm run check`.
- [ ] `npm run check` passes.
