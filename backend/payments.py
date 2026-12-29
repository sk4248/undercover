"""The rules that protect money. Every payment goes through pay()."""

import sqlite3

from fastapi import HTTPException

from backend.db import now, read_data
from backend.models import Payment
from backend.records import outcome


def money(amount: float) -> str:
    return f"${amount:,.2f}"


def approval_limit() -> float:
    """Return the largest payout that needs no sign-off."""
    return read_data("company.json")["payout_approval_limit"]


def refuse(reason: str) -> HTTPException:
    return HTTPException(409, reason)


def pay(db: sqlite3.Connection, claim_id: str, amount: float) -> Payment:
    """Pay a claim, or refuse with the reason."""
    decision = outcome(db, "decision", claim_id)
    if decision is None or decision["decision"] != "approve":
        raise refuse("The claim has not been approved")
    if outcome(db, "payment", claim_id):
        raise refuse("The claim has already been paid")
    if amount != decision["payout"]:
        raise refuse(f"The approved payout is {money(decision['payout'])}")
    if amount > approval_limit() and not outcome(db, "sign_off", claim_id):
        raise refuse(
            f"A payout over {money(approval_limit())} needs a handler's sign-off"
        )
    payment = Payment(amount=amount, paid_at=now())
    db.execute(
        "INSERT INTO payments VALUES (?, ?, ?)",
        (claim_id, payment.amount, payment.paid_at),
    )
    return payment
