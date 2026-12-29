# Status

Building the pilot from `docs/PLAN.md`. Phase 1 of 6 is done.

## Built

- `backend/`: SQLite seeded from `data/`, with operations to read the queue, a claim, its policy and claim history, the policy wording and the handlers
- `agent/` and `dashboard/`: still the hello-world skeleton

## Running it

- `npm run dev`: the backend on port 8000 and the dashboard on port 5173
- `uv run -m backend.reset`: start the queue again from `data/`
- `npm run check`: every check
