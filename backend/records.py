"""The operations that read UnderCover's records."""

import json
import sqlite3
from typing import Any

from fastapi import APIRouter, HTTPException

from backend.db import DATA, connect, read_data
from backend.models import Claim, Handler, Policy, PreviousClaim, QueueEntry, Text

router = APIRouter(prefix="/api")


def claim_record(db: sqlite3.Connection, claim_id: str) -> dict[str, Any]:
    """Return a claim with its status and customer name, or raise a 404."""
    row = db.execute(
        "SELECT status, data FROM claims WHERE claim_id = ?", (claim_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(404, "Unknown claim")
    claim = json.loads(row["data"])
    name = customer_record(db, claim["customer_id"])["name"]
    return claim | {"status": row["status"], "customer_name": name}


def customer_record(db: sqlite3.Connection, customer_id: str) -> dict[str, Any]:
    """Return a customer's full record, which holds personal data."""
    row = db.execute(
        "SELECT data FROM customers WHERE customer_id = ?", (customer_id,)
    ).fetchone()
    return json.loads(row["data"])


@router.get("/claims", operation_id="list_claims")
def list_claims() -> list[QueueEntry]:
    """List the claims queue in order."""
    with connect() as db:
        ids = db.execute("SELECT claim_id FROM claims ORDER BY position").fetchall()
        return [QueueEntry(**claim_record(db, row["claim_id"])) for row in ids]


@router.get("/claims/{claim_id}", operation_id="get_claim")
def get_claim(claim_id: str) -> Claim:
    """Get one claim in full, with its documents."""
    with connect() as db:
        return Claim(**claim_record(db, claim_id))


@router.get("/claims/{claim_id}/policy", operation_id="get_claim_policy")
def get_claim_policy(claim_id: str) -> Policy:
    """Get the policy behind a claim, with its plan limits and add-ons."""
    with connect() as db:
        policy_id = claim_record(db, claim_id)["policy_id"]
        row = db.execute(
            "SELECT data FROM policies WHERE policy_id = ?", (policy_id,)
        ).fetchone()
    policy = json.loads(row["data"])
    plans = read_data("plans.json")
    return Policy(
        **policy
        | {
            "plan": next(p for p in plans["plans"] if p["plan"] == policy["plan"]),
            "add_ons": [
                a for a in plans["add_ons"] if a["add_on"] in policy["add_ons"]
            ],
            "deductible_applies_to": plans["deductible_applies_to"],
        }
    )


@router.get("/claims/{claim_id}/history", operation_id="get_claim_history")
def get_claim_history(claim_id: str) -> list[PreviousClaim]:
    """List the earlier claims of the customer who made a claim."""
    with connect() as db:
        customer_id = claim_record(db, claim_id)["customer_id"]
        customer = customer_record(db, customer_id)
    return [PreviousClaim(**claim) for claim in customer["previous_claims"]]


@router.get("/policy-wording", operation_id="get_policy_wording")
def get_policy_wording() -> Text:
    """Get the policy wording, the contract with the customer."""
    return Text(text=(DATA / "policy_wording.md").read_text(encoding="utf-8"))


@router.get("/handlers", operation_id="list_handlers")
def list_handlers() -> list[Handler]:
    """List the claims handlers."""
    return [Handler(**handler) for handler in read_data("handlers.json")]
