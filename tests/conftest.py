import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    # Start and finish every test from a clean dataset and empty actions_log.jsonl.
    with TestClient(app) as c:
        c.post("/reset")
        yield c
        c.post("/reset")


def call_tool(client: TestClient, tool: str, caller_id: str, role: str, args: dict | None = None):
    return client.post(
        f"/tools/{tool}",
        json={"caller_id": caller_id, "role": role, "args": args or {}},
    )
