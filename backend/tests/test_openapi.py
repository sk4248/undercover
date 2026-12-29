from backend.main import app

OPERATIONS = {
    "health",
    "list_claims",
    "get_claim",
    "get_claim_policy",
    "get_claim_history",
    "get_policy_wording",
    "get_agent_instructions",
    "list_handlers",
    "start_claim",
    "add_claim_step",
    "list_claim_steps",
    "record_decision",
    "pay_claim",
    "finish_claim",
    "sign_off_claim",
}


def operations():
    for path in app.openapi()["paths"].values():
        yield from path.values()


def test_every_operation_is_named_and_described():
    assert {operation["operationId"] for operation in operations()} == OPERATIONS
    for operation in operations():
        assert operation["description"]
        assert "\n" not in operation["description"]


def test_no_input_is_optional():
    schemas = app.openapi().get("components", {}).get("schemas", {})
    for operation in operations():
        assert all(p["required"] for p in operation.get("parameters", []))
        if body := operation.get("requestBody"):
            assert body["required"]
            reference = body["content"]["application/json"]["schema"]["$ref"]
            schema = schemas[reference.rsplit("/", 1)[-1]]
            assert set(schema["required"]) == set(schema["properties"])
