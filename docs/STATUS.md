# Status

Building the pilot from `docs/PLAN.md`. Phases 1 to 5 of 6 are done.

## Built

- `backend/`: SQLite seeded from `data/`, with operations to read the queue, a claim, its policy and claim history, the policy wording and the handlers
- `backend/`: operations to work a claim (start, steps, decision, payment, finish) and to sign it off, with the payment rules in `backend/payments.py`
- `agent/`: the UnderCover Agent, with tools tied to one claim, its steps saved on the claim, and the command line. Its instructions are in `backend/instructions.md`
- `dashboard/`: the queue and each claim in full, with its decision and the agent's steps, refreshed every 2 seconds; a handler's sign-off; and the agent's instructions, read only
- `e2e/`: the queue test, on its own ports (8001 and 5174) and database

## Running it

- `npm run dev`: the backend on port 8000 and the dashboard at http://localhost:5173
- `uv run -m agent`: work every waiting claim in queue order (needs `npm run dev` running)
- `uv run -m agent CLM-1001`: work one claim
- `uv run -m backend.reset`: start the queue again from `data/`
- `npm run check`: every check
