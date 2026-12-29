import pytest
from fastapi.testclient import TestClient

from agent import main
from backend import db
from backend.main import app


@pytest.fixture(autouse=True)
def client(tmp_path, monkeypatch):
    """Point the agent at a backend with its own database."""
    monkeypatch.setenv("UNDERCOVER_DB", str(tmp_path / "test.db"))
    db.reset()
    monkeypatch.setattr(main, "backend", lambda: TestClient(app))
    return TestClient(app)
