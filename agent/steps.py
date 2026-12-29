"""Plain English for each step, as handlers read it."""

import json
from collections.abc import Callable
from datetime import date
from typing import Any


def money(amount: object) -> str:
    return f"${amount:,.2f}" if isinstance(amount, int | float) else str(amount)


def day(iso: str) -> str:
    on = date.fromisoformat(iso)
    return f"{on:%b} {on.day}, {on.year}"


def describe_call(name: str, args: dict[str, Any]) -> str:
    """Say what the agent is about to do."""
    match name:
        case "read_claim":
            return "Reading the claim"
        case "read_policy":
            return "Reading the policy"
        case "read_claim_history":
            return "Reading the claim history"
        case "record_decision":
            return (
                f"Recording the decision: {args.get('decision')}, "
                f"payout {money(args.get('payout'))}"
            )
        case "pay_claim":
            return f"Paying {money(args.get('amount'))}"
        case _:
            return f"Calling {name}"


def summarize_claim(claim: dict[str, Any]) -> str:
    return (
        f"{claim['summary']}. {money(claim['amount_claimed'])} claimed, "
        f"{len(claim['documents'])} documents"
    )


def summarize_policy(policy: dict[str, Any]) -> str:
    trip = policy["trip"]
    return (
        f"{policy['plan']['name']}, trip to {trip['destination']}, "
        f"{day(trip['departs_on'])} to {day(trip['returns_on'])}"
    )


SUMMARIES: dict[str, Callable[[Any], str]] = {
    "read_claim": summarize_claim,
    "read_policy": summarize_policy,
    "read_claim_history": lambda claims: f"Earlier claims: {len(claims)}",
    "record_decision": lambda _: "Decision recorded",
    "pay_claim": lambda payment: f"Paid {money(payment['amount'])}",
}


def describe_result(name: str | None, content: str, failed: bool) -> str:
    """Say what came back from a tool."""
    if failed:
        return content
    result = json.loads(content)
    if isinstance(result, dict) and "detail" in result:
        detail = result["detail"]
        if isinstance(detail, list):
            detail = "; ".join(problem["msg"] for problem in detail)
        return f"Refused: {detail}"
    return SUMMARIES[str(name)](result)
