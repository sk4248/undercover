"""The shapes the API takes and returns."""

from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field

Status = Literal["waiting", "in_progress", "waiting_for_sign_off", "decided"]
DecisionKind = Literal["approve", "decline", "refer"]
StepKind = Literal["action", "result", "message"]


def to_cents(amount: float) -> float:
    return round(amount, 2)


Money = Annotated[float, Field(ge=0, allow_inf_nan=False), AfterValidator(to_cents)]
Required = Annotated[str, Field(min_length=1)]


class Start(BaseModel):
    thread_id: Required


class NewStep(BaseModel):
    thread_id: Required
    kind: StepKind
    text: Required


class NewDecision(BaseModel):
    decision: DecisionKind
    payout: Money
    reason: Required
    policy_section: Annotated[int, Field(ge=1, le=12)]


class NewPayment(BaseModel):
    amount: Money


class NewSignOff(BaseModel):
    handler_id: Required


class Step(NewStep):
    step_id: int
    created_at: str


class Decision(NewDecision):
    decided_at: str


class Payment(BaseModel):
    amount: float
    paid_at: str


class SignOff(BaseModel):
    handler_id: str
    handler_name: str
    signed_at: str


class Item(BaseModel):
    description: str
    category: str
    amount: float


class Document(BaseModel):
    name: str
    type: str
    content: str


class ClaimSummary(BaseModel):
    claim_id: str
    customer_name: str
    claim_type: str
    summary: str
    amount_claimed: float
    status: Status


class QueueEntry(ClaimSummary):
    decision: DecisionKind | None


class Claim(ClaimSummary):
    policy_id: str
    customer_id: str
    submitted_on: str
    incident_date: str
    incident_location: str
    story: str
    items: list[Item]
    documents: list[Document]
    decision: Decision | None
    sign_off: SignOff | None
    payment: Payment | None


class Trip(BaseModel):
    destination: str
    departs_on: str
    returns_on: str
    trip_cost: float


class Policy(BaseModel):
    policy_id: str
    plan: dict[str, str | float]
    add_ons: list[dict[str, str | float]]
    deductible_applies_to: list[str]
    purchased_on: str
    sold_through: str
    trip: Trip
    travelers: list[str]
    status: str


class PreviousClaim(BaseModel):
    claim_id: str
    filed_on: str
    incident_date: str
    claim_type: str
    summary: str
    outcome: str
    amount_paid: float


class Handler(BaseModel):
    handler_id: str
    name: str
    role: str
    can_approve_over_limit: bool


class Text(BaseModel):
    text: str
