"""SQLite storage, seeded from data/."""

import json
import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).parent.parent
DATA = ROOT / "data"

SCHEMA = """
DROP TABLE IF EXISTS claims;
DROP TABLE IF EXISTS policies;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS decisions;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS sign_offs;
DROP TABLE IF EXISTS steps;

CREATE TABLE claims (
    claim_id TEXT PRIMARY KEY,
    position INTEGER NOT NULL,
    status TEXT NOT NULL,
    data TEXT NOT NULL
);
CREATE TABLE policies (policy_id TEXT PRIMARY KEY, data TEXT NOT NULL);
CREATE TABLE customers (customer_id TEXT PRIMARY KEY, data TEXT NOT NULL);

-- One decision, one sign-off and one payment per claim.
CREATE TABLE decisions (
    claim_id TEXT PRIMARY KEY,
    decision TEXT NOT NULL,
    payout REAL NOT NULL,
    reason TEXT NOT NULL,
    policy_section INTEGER NOT NULL,
    decided_at TEXT NOT NULL
);
CREATE TABLE sign_offs (
    claim_id TEXT PRIMARY KEY,
    handler_id TEXT NOT NULL,
    handler_name TEXT NOT NULL,
    signed_at TEXT NOT NULL
);
CREATE TABLE payments (
    claim_id TEXT PRIMARY KEY,
    amount REAL NOT NULL,
    paid_at TEXT NOT NULL
);
CREATE TABLE steps (
    step_id INTEGER PRIMARY KEY,
    claim_id TEXT NOT NULL,
    thread_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    text TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def read_data(name: str) -> Any:
    """Read one of the JSON files in data/."""
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def now() -> str:
    """Return the current time, to record when something happened."""
    return datetime.now(UTC).isoformat(timespec="seconds")


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    """Open the database, committing if the block succeeds."""
    db = sqlite3.connect(os.getenv("UNDERCOVER_DB") or ROOT / "undercover.db")
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()


def reset() -> dict[str, int]:
    """Replace the database with the records in data/ and count them."""
    claims = read_data("claims.json")
    policies = read_data("policies.json")
    customers = read_data("customers.json")
    with connect() as db:
        db.executescript(SCHEMA)
        db.executemany(
            "INSERT INTO claims VALUES (?, ?, 'waiting', ?)",
            [(c["claim_id"], i, json.dumps(c)) for i, c in enumerate(claims)],
        )
        db.executemany(
            "INSERT INTO policies VALUES (?, ?)",
            [(p["policy_id"], json.dumps(p)) for p in policies],
        )
        db.executemany(
            "INSERT INTO customers VALUES (?, ?)",
            [(c["customer_id"], json.dumps(c)) for c in customers],
        )
    return {
        "claims": len(claims),
        "policies": len(policies),
        "customers": len(customers),
    }


def prepare() -> None:
    """Seed the database if it is new."""
    with connect() as db:
        seeded = db.execute("SELECT 1 FROM sqlite_master WHERE name = 'claims'")
        is_new = seeded.fetchone() is None
    if is_new:
        reset()
