"""The UnderCover Agent."""

import os
from collections.abc import Callable

import httpx
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AnyMessage, ToolMessage
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from agent.steps import describe_call, describe_result, money
from agent.tools import tools_for

load_dotenv(override=True)

BACKEND_URL = "http://localhost:8000"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-6-luna"
# A claim takes about 13 graph steps; this stops a model that loops.
RECURSION_LIMIT = 30

Log = Callable[[str, str], None]


def backend() -> httpx.Client:
    """Return a client for the UnderCover backend."""
    return httpx.Client(base_url=BACKEND_URL, timeout=10)


def model() -> ChatOpenAI:
    """Return the model named in MODEL_NAME, or GPT-6 Luna by default."""
    name = os.getenv("MODEL_NAME")
    return ChatOpenAI(
        model=name or DEFAULT_MODEL,
        base_url=OPENROUTER_BASE_URL,
        api_key=SecretStr(os.environ["OPENROUTER_API_KEY"]),
        reasoning_effort=None if name else "low",
    )


def step_log(client: httpx.Client, claim_id: str, thread_id: str) -> Log:
    """Return a function that prints a step and saves it on the claim."""

    def log(kind: str, text: str) -> None:
        print(f"  {text}")
        client.post(
            f"/api/claims/{claim_id}/steps",
            json={"thread_id": thread_id, "kind": kind, "text": text},
        ).raise_for_status()

    return log


def system_prompt(client: httpx.Client) -> str:
    """Return the agent's instructions followed by the policy wording."""
    parts = [
        client.get(path).raise_for_status().json()["text"]
        for path in ("/api/agent-instructions", "/api/policy-wording")
    ]
    return "\n\n".join(parts)


def settle(client: httpx.Client, claim_id: str, log: Log) -> None:
    """Pay an approval the model left unpaid, then finish the claim."""
    claim = client.get(f"/api/claims/{claim_id}").raise_for_status().json()
    decision = claim["decision"]
    if decision and decision["decision"] == "approve" and not claim["payment"]:
        # The backend refuses this for a payout that needs sign-off.
        paid = client.post(
            f"/api/claims/{claim_id}/payment", json={"amount": decision["payout"]}
        )
        if paid.is_success:
            log("result", f"Paid {money(decision['payout'])}")
    client.post(f"/api/claims/{claim_id}/finish").raise_for_status()


def log_message(message: AnyMessage, log: Log) -> None:
    """Log what a model reply or a tool result says."""
    if isinstance(message, ToolMessage):
        failed = message.status == "error"
        log("result", describe_result(message.name, message.text, failed))
        return
    if message.text:
        log("message", message.text)
    for call in getattr(message, "tool_calls", []):
        log("action", describe_call(call["name"], call["args"]))


def work(claim_id: str, thread_id: str, llm: BaseChatModel, log: Log) -> str:
    """Let the agent work a claim that has been started, logging as it goes."""
    log("action", "Reading the instructions and the policy wording")
    with backend() as client:
        agent = create_agent(
            llm,
            tools=tools_for(client, claim_id),
            system_prompt=system_prompt(client),
        )
        updates = agent.stream(
            {"messages": [{"role": "user", "content": f"Claim {claim_id}"}]},
            config={
                "configurable": {"thread_id": thread_id},
                "recursion_limit": RECURSION_LIMIT,
            },
            stream_mode="updates",
        )
        reply = ""
        for update in updates:
            for message in (m for node in update.values() for m in node["messages"]):
                log_message(message, log)
                if not isinstance(message, ToolMessage):
                    reply = message.text or reply
    return reply


def run(claim_id: str, thread_id: str, llm: BaseChatModel | None = None) -> str:
    """Run the agent on one waiting claim and return its final reply."""
    llm = llm or model()
    with backend() as client:
        client.post(
            f"/api/claims/{claim_id}/start", json={"thread_id": thread_id}
        ).raise_for_status()
        log = step_log(client, claim_id, thread_id)
        try:
            return work(claim_id, thread_id, llm, log)
        finally:
            settle(client, claim_id, log)
