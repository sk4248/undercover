from fastapi.testclient import TestClient

from backend import db, reset
from backend.main import app


def test_reset_reports_what_it_loaded(capsys):
    reset.main()
    assert capsys.readouterr().out == (
        "Loaded 25 claims, 50 policies and 49 customers.\n"
    )


def test_startup_seeds_a_new_database(tmp_path, monkeypatch):
    monkeypatch.setenv("UNDERCOVER_DB", str(tmp_path / "new.db"))
    with TestClient(app) as started:
        assert len(started.get("/api/claims").json()) == 25


def test_startup_keeps_an_existing_database():
    with db.connect() as connection:
        connection.execute("UPDATE claims SET status = 'decided'")
    with TestClient(app) as started:
        assert started.get("/api/claims").json()[0]["status"] == "decided"


def test_list_claims(client):
    claims = client.get("/api/claims").json()
    assert len(claims) == 25
    assert claims[0]["claim_id"] == "CLM-1001"
    assert claims[0]["customer_name"] == "Maya Patel"
    assert {claim["status"] for claim in claims} == {"waiting"}


def test_get_claim(client):
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["amount_claimed"] == 420
    assert len(claim["items"]) == 3
    assert claim["documents"][0]["type"] == "carrier_report"


def test_unknown_claim(client):
    for path in ["", "/policy", "/history"]:
        assert client.get(f"/api/claims/CLM-9999{path}").status_code == 404


def test_get_claim_policy(client):
    policy = client.get("/api/claims/CLM-1009/policy").json()
    assert policy["plan"]["plan"] == "premium"
    assert policy["plan"]["per_item_limit"] == 300
    assert policy["add_ons"][0]["electronics_per_item_limit"] == 1200
    assert policy["deductible_applies_to"] == ["baggage", "emergency_medical"]


def test_history_has_no_personal_data(client):
    history = client.get("/api/claims/CLM-1002/history").json()
    assert [claim["claim_id"] for claim in history] == ["CLM-0238", "CLM-0907"]
    assert not {"email", "phone", "date_of_birth", "address"} & set(history[0])


def test_get_policy_wording(client):
    assert "Policy Wording" in client.get("/api/policy-wording").json()["text"]


def test_get_agent_instructions(client):
    text = client.get("/api/agent-instructions").json()["text"]
    assert text.startswith("# UnderCover Agent instructions")


def test_list_handlers(client):
    handlers = client.get("/api/handlers").json()
    assert [handler["handler_id"] for handler in handlers] == [
        "HND-01",
        "HND-02",
        "HND-03",
    ]
    assert "email" not in handlers[0]
