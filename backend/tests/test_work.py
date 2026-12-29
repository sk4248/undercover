import pytest

# CLM-1003 claims $3,800 and CLM-1001 claims $420.
LARGE = "/api/claims/CLM-1003"
SMALL = "/api/claims/CLM-1001"


@pytest.fixture
def post(client):
    def send(path, body=None):
        return client.post(path, json=body)

    return send


@pytest.fixture
def decide(post):
    def start_and_decide(claim, payout, decision="approve"):
        post(f"{claim}/start", {"thread_id": "thread-1"})
        return post(f"{claim}/decision", a_decision(payout, decision))

    return start_and_decide


def a_decision(payout, decision="approve"):
    return {
        "decision": decision,
        "payout": payout,
        "reason": "The carrier canceled the flight. The receipts support the costs.",
        "policy_section": 3,
    }


def test_start_claim(post):
    assert post(f"{SMALL}/start", {"thread_id": "a"}).json()["status"] == "in_progress"
    assert post(f"{SMALL}/start", {"thread_id": "b"}).status_code == 409


def test_steps_are_listed_in_order(client, post):
    post(f"{SMALL}/start", {"thread_id": "a"})
    post(f"{SMALL}/steps", {"thread_id": "a", "kind": "action", "text": "Reading"})
    post(f"{SMALL}/steps", {"thread_id": "a", "kind": "result", "text": "Read"})
    steps = client.get(f"{SMALL}/steps").json()
    assert [step["text"] for step in steps] == ["Started work", "Reading", "Read"]


def test_small_approval_is_paid_and_decided(client, post, decide):
    assert decide(SMALL, 420).status_code == 200
    assert post(f"{SMALL}/payment", {"amount": 420}).json()["amount"] == 420
    assert post(f"{SMALL}/finish").json()["status"] == "decided"
    assert client.get("/api/claims").json()[0]["decision"] == "approve"


def test_large_approval_waits_for_a_handler(post, decide):
    decide(LARGE, 3750)
    refused = post(f"{LARGE}/payment", {"amount": 3750})
    assert refused.status_code == 409
    assert "sign-off" in refused.json()["detail"]
    assert post(f"{LARGE}/finish").json()["status"] == "waiting_for_sign_off"
    assert post(f"{LARGE}/payment", {"amount": 3750}).status_code == 409
    signed = post(f"{LARGE}/sign-off", {"handler_id": "HND-01"}).json()
    assert signed["status"] == "decided"
    assert signed["payment"]["amount"] == 3750
    assert signed["sign_off"]["handler_name"] == "Dana Whitfield"


@pytest.mark.parametrize(("payout", "status"), [(1000.00, 200), (1000.01, 409)])
def test_approval_limit(post, decide, payout, status):
    decide(LARGE, payout)
    assert post(f"{LARGE}/payment", {"amount": payout}).status_code == status


def test_no_payment_without_a_decision(post):
    post(f"{SMALL}/start", {"thread_id": "a"})
    assert post(f"{SMALL}/payment", {"amount": 420}).status_code == 409


@pytest.mark.parametrize("decision", ["decline", "refer"])
def test_no_payment_unless_approved(post, decide, decision):
    decide(SMALL, 0, decision)
    assert post(f"{SMALL}/payment", {"amount": 0}).status_code == 409
    assert post(f"{SMALL}/finish").json()["status"] == "decided"


def test_no_payment_of_another_amount(post, decide):
    decide(LARGE, 900)
    assert post(f"{LARGE}/payment", {"amount": 3000}).status_code == 409


def test_no_second_payment(post, decide):
    decide(SMALL, 420)
    post(f"{SMALL}/payment", {"amount": 420})
    assert post(f"{SMALL}/payment", {"amount": 420}).status_code == 409


def test_no_second_decision(post, decide):
    decide(LARGE, 3750)
    post(f"{LARGE}/payment", {"amount": 3750})
    assert post(f"{LARGE}/decision", a_decision(900)).status_code == 409


def test_no_decision_on_a_claim_nobody_started(post):
    assert post(f"{SMALL}/decision", a_decision(420)).status_code == 409
    assert post(f"{SMALL}/finish").status_code == 409


def test_finish_without_a_decision_returns_the_claim_to_the_queue(post):
    post(f"{SMALL}/start", {"thread_id": "a"})
    assert post(f"{SMALL}/finish").json()["status"] == "waiting"


def test_sign_off_needs_a_known_handler(post, decide):
    decide(LARGE, 3750)
    post(f"{LARGE}/finish")
    assert post(f"{LARGE}/sign-off", {"handler_id": "HND-99"}).status_code == 422


def test_no_sign_off_unless_waiting_for_one(post, decide):
    decide(SMALL, 420)
    assert post(f"{SMALL}/sign-off", {"handler_id": "HND-01"}).status_code == 409


@pytest.mark.parametrize(
    "change",
    [
        {"payout": 0},
        {"payout": 421},
        {"payout": -1},
        {"decision": "decline"},
        {"policy_section": 0},
        {"policy_section": 13},
        {"reason": ""},
    ],
)
def test_invalid_decision(post, change):
    post(f"{SMALL}/start", {"thread_id": "a"})
    assert post(f"{SMALL}/decision", a_decision(420) | change).status_code == 422
