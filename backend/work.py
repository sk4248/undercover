"""The operations that work a claim: steps, decision, payment and sign-off."""

import sqlite3

from fastapi import APIRouter, HTTPException

from backend.db import connect, now, read_data
from backend.models import (
    Claim,
    Decision,
    NewDecision,
    NewPayment,
    NewSignOff,
    NewStep,
    Payment,
    Start,
    Status,
    Step,
)
from backend.payments import approval_limit, pay, refuse
from backend.records import claim_record

router = APIRouter(prefix="/api/claims/{claim_id}")


def set_status(db: sqlite3.Connection, claim_id: str, status: Status) -> None:
    db.execute("UPDATE claims SET status = ? WHERE claim_id = ?", (status, claim_id))


def add_step(db: sqlite3.Connection, claim_id: str, step: NewStep) -> Step:
    created_at = now()
    inserted = db.execute(
        "INSERT INTO steps (claim_id, thread_id, kind, text, created_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (claim_id, step.thread_id, step.kind, step.text, created_at),
    )
    return Step(
        **step.model_dump(), step_id=inserted.lastrowid or 0, created_at=created_at
    )


@router.post("/start", operation_id="start_claim")
def start_claim(claim_id: str, start: Start) -> Claim:
    """Mark a waiting claim as being worked on."""
    with connect() as db:
        claim_record(db, claim_id)
        started = db.execute(
            "UPDATE claims SET status = 'in_progress' "
            "WHERE claim_id = ? AND status = 'waiting'",
            (claim_id,),
        )
        if not started.rowcount:
            raise refuse("Only a waiting claim can be started")
        add_step(
            db,
            claim_id,
            NewStep(thread_id=start.thread_id, kind="action", text="Started work"),
        )
        return Claim(**claim_record(db, claim_id))


@router.post("/steps", operation_id="add_claim_step")
def add_claim_step(claim_id: str, step: NewStep) -> Step:
    """Record one step the agent took on a claim."""
    with connect() as db:
        claim_record(db, claim_id)
        return add_step(db, claim_id, step)


@router.get("/steps", operation_id="list_claim_steps")
def list_claim_steps(claim_id: str) -> list[Step]:
    """List the steps taken on a claim, oldest first."""
    with connect() as db:
        claim_record(db, claim_id)
        rows = db.execute(
            "SELECT * FROM steps WHERE claim_id = ? ORDER BY step_id", (claim_id,)
        ).fetchall()
    return [Step(**dict(row)) for row in rows]


@router.post("/decision", operation_id="record_decision")
def record_decision(claim_id: str, decision: NewDecision) -> Decision:
    """Record the decision on a claim that is being worked on."""
    with connect() as db:
        claim = claim_record(db, claim_id)
        if claim["status"] != "in_progress":
            raise refuse("The claim is not being worked on")
        if claim["decision"]:
            raise refuse("The claim already has a decision")
        if decision.decision == "approve":
            if not 0 < decision.payout <= claim["amount_claimed"]:
                raise HTTPException(
                    422, "An approval pays more than 0 and no more than was claimed"
                )
        elif decision.payout != 0:
            raise HTTPException(422, "A decline or referral pays 0")
        saved = Decision(**decision.model_dump(), decided_at=now())
        db.execute(
            "INSERT INTO decisions VALUES (?, ?, ?, ?, ?, ?)",
            (
                claim_id,
                saved.decision,
                saved.payout,
                saved.reason,
                saved.policy_section,
                saved.decided_at,
            ),
        )
    return saved


@router.post("/payment", operation_id="pay_claim")
def pay_claim(claim_id: str, payment: NewPayment) -> Payment:
    """Pay an approved claim the amount of its approved payout."""
    with connect() as db:
        claim_record(db, claim_id)
        return pay(db, claim_id, payment.amount)


@router.post("/finish", operation_id="finish_claim")
def finish_claim(claim_id: str) -> Claim:
    """End work on a claim and move it on according to its decision."""
    with connect() as db:
        claim = claim_record(db, claim_id)
        if claim["status"] != "in_progress":
            raise refuse("The claim is not being worked on")
        decision = claim["decision"]
        if decision is None:
            set_status(db, claim_id, "waiting")
        elif decision["payout"] > approval_limit():
            set_status(db, claim_id, "waiting_for_sign_off")
        else:
            set_status(db, claim_id, "decided")
        return Claim(**claim_record(db, claim_id))


@router.post("/sign-off", operation_id="sign_off_claim")
def sign_off_claim(claim_id: str, sign_off: NewSignOff) -> Claim:
    """Sign off a large payout as a handler, which pays the claim."""
    with connect() as db:
        claim = claim_record(db, claim_id)
        if claim["status"] != "waiting_for_sign_off":
            raise refuse("The claim is not waiting for sign-off")
        handler = next(
            (
                h
                for h in read_data("handlers.json")
                if h["handler_id"] == sign_off.handler_id
                and h["can_approve_over_limit"]
            ),
            None,
        )
        if handler is None:
            raise HTTPException(422, "Not a handler who can sign off this payout")
        db.execute(
            "INSERT INTO sign_offs VALUES (?, ?, ?, ?)",
            (claim_id, handler["handler_id"], handler["name"], now()),
        )
        pay(db, claim_id, claim["decision"]["payout"])
        set_status(db, claim_id, "decided")
        return Claim(**claim_record(db, claim_id))
