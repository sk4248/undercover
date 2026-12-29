"""Work claims from the command line: uv run -m agent [CLAIM_ID ...]."""

import sys
from typing import Any
from uuid import uuid4

import httpx
from langgraph.errors import GraphRecursionError

from agent import main as claim_agent
from agent.steps import money

STATUSES = {
    "waiting": "Waiting",
    "in_progress": "In progress",
    "waiting_for_sign_off": "Waiting for sign-off",
    "decided": "Decided",
}


def get(path: str) -> Any:
    with claim_agent.backend() as client:
        response = client.get(path)
    if response.status_code == httpx.codes.NOT_FOUND:
        sys.exit(f"Not found: {path.rsplit('/', 1)[-1]}")
    return response.raise_for_status().json()


def summarize(claim: dict[str, Any]) -> str:
    line = f"{claim['claim_id']}: {STATUSES[claim['status']]}"
    if decision := claim["decision"]:
        line += (
            f". {decision['decision'].title()} {money(decision['payout'])}, "
            f"section {decision['policy_section']}. {decision['reason']}"
        )
    return line


def work(claim_id: str) -> None:
    """Run the agent on one claim if it is waiting."""
    claim = get(f"/api/claims/{claim_id}")
    if claim["status"] != "waiting":
        print(f"{summarize(claim)}\n  Only a waiting claim can be worked.")
        return
    print(f"{claim_id}: {claim['summary']}")
    try:
        claim_agent.run(claim_id, str(uuid4()))
    except GraphRecursionError:
        print("  Stopped: the agent took too many steps")
    print(summarize(get(f"/api/claims/{claim_id}")))


def main(claim_ids: list[str]) -> None:
    """Work the claims named, or every waiting claim in queue order."""
    if not claim_ids:
        queue = get("/api/claims")
        claim_ids = [c["claim_id"] for c in queue if c["status"] == "waiting"]
    for claim_id in claim_ids:
        work(claim_id)


if __name__ == "__main__":
    main(sys.argv[1:])
