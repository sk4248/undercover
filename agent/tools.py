"""The agent's tools. Each is tied to the one claim being worked."""

from typing import Literal

import httpx
from langchain_core.tools import BaseTool, tool


def tools_for(client: httpx.Client, claim_id: str) -> list[BaseTool]:
    """Return the tools for working one claim."""

    def call(method: str, path: str, body: dict[str, object] | None = None) -> str:
        # A refusal goes back to the model; a broken backend stops the run.
        response = client.request(method, f"/api/claims/{claim_id}{path}", json=body)
        if response.is_server_error:
            response.raise_for_status()
        return response.text

    @tool
    def read_claim() -> str:
        """Read the claim: the customer's story, the items and the documents."""
        return call("GET", "")

    @tool
    def read_policy() -> str:
        """Read the customer's policy: plan limits, add-ons, trip and travelers."""
        return call("GET", "/policy")

    @tool
    def read_claim_history() -> str:
        """Read the customer's earlier claims."""
        return call("GET", "/history")

    @tool
    def record_decision(
        decision: Literal["approve", "decline", "refer"],
        payout: float,
        reason: str,
        policy_section: int,
    ) -> str:
        """Record your decision on the claim, once.

        Args:
            decision: approve, decline or refer.
            payout: the amount to pay in US dollars, 0 unless you approve.
            reason: two or three sentences explaining the decision.
            policy_section: the number of the wording's section that decides it.
        """
        return call(
            "POST",
            "/decision",
            {
                "decision": decision,
                "payout": payout,
                "reason": reason,
                "policy_section": policy_section,
            },
        )

    @tool
    def pay_claim(amount: float) -> str:
        """Pay the claim its approved payout. Record the approval first."""
        return call("POST", "/payment", {"amount": amount})

    return [read_claim, read_policy, read_claim_history, record_decision, pay_claim]
