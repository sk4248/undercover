# Status

The pilot in `docs/PLAN.md` is built: all six phases.

## Built

- `backend/`: SQLite seeded from `data/`, with operations to read the queue, a claim, its policy and claim history, the policy wording, the agent's instructions and the handlers, to work a claim and to sign it off. The payment rules are in `backend/payments.py`
- `agent/`: the UnderCover Agent on LangChain's `create_agent`, with five tools tied to one claim. Its steps are saved on the claim. Its instructions are in `backend/instructions.md`
- `dashboard/`: the queue; each claim in full with its decision and the agent's steps, refreshed every 2 seconds; a handler's sign-off; and the agent's instructions, read only
- `e2e/`: the queue, a sign-off and the instructions, on their own ports (8001 and 5174) and database

## Running it

The agent needs `OPENROUTER_API_KEY` in `.env`. Set `MODEL_NAME` to use another model, such as `openrouter/free`.

- `npm run dev`: the backend on port 8000 and the dashboard at http://localhost:5173
- `uv run -m agent`: work every waiting claim in queue order (needs `npm run dev` running)
- `uv run -m agent CLM-1001`: work one claim
- `uv run -m backend.reset`: start the queue again from `data/`
- `npm run check`: every check

## Known limits

- The agent works from the policy wording alone, not the claims manual
- It can decide a borderline claim differently from one run to the next
- Its decisions have not been scored against the handlers' decisions
- No sign-in, no way to refuse a sign-off and nothing to do on a referred claim
