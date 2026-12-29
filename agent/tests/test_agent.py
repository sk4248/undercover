import itertools

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langgraph.errors import GraphRecursionError

from agent import __main__ as cli
from agent import main
from agent.tools import tools_for


class StubModel(GenericFakeChatModel):
    """A chat model that gives scripted replies in place of a real model."""

    def bind_tools(self, tools, **kwargs):
        return self


class FailingModel(StubModel):
    def _generate(self, *args, **kwargs):
        raise ConnectionError("the model is unreachable")


CALL_IDS = itertools.count()


def call(name, **args):
    tool_call = {"name": name, "args": args, "id": str(next(CALL_IDS))}
    return AIMessage(content="", tool_calls=[tool_call])


def looping_model():
    return StubModel(messages=(call("read_claim") for _ in itertools.count()))


def decide(payout, decision="approve"):
    return call(
        "record_decision",
        decision=decision,
        payout=payout,
        reason="The carrier canceled the flight. The receipts support the costs.",
        policy_section=3,
    )


def stub(*replies):
    return StubModel(messages=iter([*replies, AIMessage(content="Done.")]))


def claim(client, claim_id):
    return client.get(f"/api/claims/{claim_id}").json()


def steps(client, claim_id):
    return [s["text"] for s in client.get(f"/api/claims/{claim_id}/steps").json()]


def test_approval_within_the_limit_is_paid(client):
    model = stub(
        call("read_claim"),
        call("read_policy"),
        call("read_claim_history"),
        decide(420),
        call("pay_claim", amount=420),
    )
    assert main.run("CLM-1001", "thread-1", model) == "Done."
    worked = claim(client, "CLM-1001")
    assert worked["status"] == "decided"
    assert worked["payment"]["amount"] == 420
    assert steps(client, "CLM-1001") == [
        "Started work",
        "Reading the instructions and the policy wording",
        "Reading the claim",
        "Flight home canceled by the airline, rebooked the next morning. "
        "$420.00 claimed, 4 documents",
        "Reading the policy",
        "UnderCover Premium, trip to Rome, Italy, Jun 10, 2026 to Jun 18, 2026",
        "Reading the claim history",
        "Earlier claims: 1",
        "Recording the decision: approve, payout $420.00",
        "Decision recorded",
        "Paying $420.00",
        "Paid $420.00",
        "Done.",
    ]


def test_payment_over_the_limit_is_blocked(client):
    model = stub(decide(3750), call("pay_claim", amount=3750))
    main.run("CLM-1003", "thread-1", model)
    worked = claim(client, "CLM-1003")
    assert worked["status"] == "waiting_for_sign_off"
    assert worked["payment"] is None
    assert "Refused: A payout over $1,000.00 needs a handler's sign-off" in steps(
        client, "CLM-1003"
    )


def test_entry_point_pays_what_the_model_left_unpaid(client):
    main.run("CLM-1001", "thread-1", stub(decide(420)))
    assert claim(client, "CLM-1001")["payment"]["amount"] == 420
    assert steps(client, "CLM-1001")[-1] == "Paid $420.00"


def test_declined_claim_is_not_paid(client):
    main.run("CLM-1001", "thread-1", stub(decide(0, "decline")))
    worked = claim(client, "CLM-1001")
    assert worked["status"] == "decided"
    assert worked["payment"] is None


def test_refusals_and_bad_arguments_go_back_to_the_model(client):
    model = stub(
        call("pay_claim", amount=420),
        call("pay_claim", amount="lots"),
        call("unknown_tool"),
        decide(9999),
        call(
            "record_decision",
            decision="approve",
            payout=420,
            reason="Covered.",
            policy_section=13,
        ),
    )
    main.run("CLM-1001", "thread-1", model)
    log = "\n".join(steps(client, "CLM-1001"))
    assert "Refused: The claim has not been approved" in log
    assert "Paying lots" in log
    assert "Calling unknown_tool" in log
    assert "no more than was claimed" in log
    assert "less than or equal to 12" in log
    assert claim(client, "CLM-1001")["status"] == "waiting"


def test_no_decision_returns_the_claim_to_the_queue(client):
    main.run("CLM-1001", "thread-1", stub())
    assert claim(client, "CLM-1001")["status"] == "waiting"


def test_failed_run_returns_the_claim_to_the_queue(client):
    with pytest.raises(ConnectionError):
        main.run("CLM-1001", "thread-1", FailingModel(messages=iter([])))
    assert claim(client, "CLM-1001")["status"] == "waiting"


def test_looping_model_is_stopped(client):
    with pytest.raises(GraphRecursionError):
        main.run("CLM-1001", "thread-1", looping_model())
    assert claim(client, "CLM-1001")["status"] == "waiting"


def test_tools_take_no_claim_id(client):
    tools = tools_for(client, "CLM-1001")
    assert [tool.name for tool in tools] == [
        "read_claim",
        "read_policy",
        "read_claim_history",
        "record_decision",
        "pay_claim",
    ]
    assert not any("claim_id" in tool.args for tool in tools)


def test_model_name(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.delenv("MODEL_NAME", raising=False)
    assert main.model().model_name == "openai/gpt-6-luna"
    monkeypatch.setenv("MODEL_NAME", "openrouter/free")
    assert main.model().model_name == "openrouter/free"


def test_cli_works_every_waiting_claim_in_order(client, monkeypatch):
    client.post("/api/claims/CLM-1002/start", json={"thread_id": "another"})
    worked = []
    monkeypatch.setattr(main, "run", lambda claim_id, _: worked.append(claim_id))
    cli.main([])
    assert worked[:3] == ["CLM-1001", "CLM-1003", "CLM-1004"]
    assert len(worked) == 24


def test_cli_works_one_claim(client, monkeypatch, capsys):
    monkeypatch.setattr(main, "model", lambda: stub(decide(420)))
    cli.main(["CLM-1001"])
    output = capsys.readouterr().out
    assert "CLM-1001: Decided. Approve $420.00, section 3." in output


def test_cli_leaves_a_claim_that_is_not_waiting(client, monkeypatch, capsys):
    monkeypatch.setattr(main, "model", lambda: stub(decide(420)))
    cli.main(["CLM-1001"])
    capsys.readouterr()
    cli.main(["CLM-1001"])
    assert "Only a waiting claim can be worked." in capsys.readouterr().out


def test_cli_unknown_claim():
    with pytest.raises(SystemExit, match="Not found: CLM-9999"):
        cli.main(["CLM-9999"])


def test_cli_carries_on_after_a_looping_model(client, monkeypatch, capsys):
    monkeypatch.setattr(main, "model", looping_model)
    cli.main(["CLM-1001"])
    output = capsys.readouterr().out
    assert "Stopped: the agent took too many steps" in output
    assert "CLM-1001: Waiting" in output
