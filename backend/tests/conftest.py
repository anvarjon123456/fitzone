"""Testlar alohida vaqtinchalik SQLite bazada ishlaydi."""
import os
import tempfile

_db = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["DATABASE_URL"] = f"sqlite:///{_db}"
os.environ["SCHEDULER"] = "false"
os.environ["SEED_DEMO"] = "true"
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest-only-0123456789"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.seed import reset  # noqa: E402


@pytest.fixture()
def client():
    reset()
    with TestClient(app) as c:
        yield c


def login(c, email, pw):
    r = c.post("/api/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


@pytest.fixture()
def member(client):
    return login(client, "user@fit.uz", "user123")


@pytest.fixture()
def admin(client):
    return login(client, "admin@fit.uz", "admin123")


@pytest.fixture()
def trainer(client):
    return login(client, "trainer@fit.uz", "trainer123")
