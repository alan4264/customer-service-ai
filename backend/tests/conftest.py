import os
import sys
import tempfile

import pytest

# These must be set before any app module is imported:
# app.database reads DATABASE_URL at import time, and the OpenAI clients
# need an API key to be created (no real requests are made in tests).
_TEST_DIR = tempfile.mkdtemp(prefix="cs-ai-tests-")
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(_TEST_DIR, 'test.db')}"
os.environ.setdefault("OPENAI_API_KEY", "test-key")

# Make "app" and "services" importable when pytest runs from backend/
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Customer, Order  # noqa: E402
from services import conversation_service, vector_service  # noqa: E402


@pytest.fixture(autouse=True)
def db():
    """Fresh tables with two customers and three orders for every test."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    session = SessionLocal()
    john = Customer(name="John Smith", email="john@example.com")
    alice = Customer(name="Alice Brown", email="alice@example.com")
    session.add_all([john, alice])
    session.flush()
    session.add_all([
        Order(order_number="ORD-1001", customer_id=john.id,
              product_name="Wireless Headphones", quantity=1,
              total_amount=89.99, status="shipped",
              tracking_number="TRK123456"),
        Order(order_number="ORD-1002", customer_id=john.id,
              product_name="Mechanical Keyboard", quantity=1,
              total_amount=129.99, status="processing"),
        Order(order_number="ORD-1003", customer_id=alice.id,
              product_name="USB-C Hub", quantity=2,
              total_amount=59.98, status="delivered",
              tracking_number="TRK789012"),
    ])
    session.commit()

    yield session

    session.close()


@pytest.fixture(autouse=True)
def clear_conversations():
    conversation_service.conversations.clear()
    yield
    conversation_service.conversations.clear()


@pytest.fixture
def vector_store(tmp_path, monkeypatch):
    """Point the vector store at an empty temporary folder."""
    monkeypatch.setattr(vector_service, "STORE_DIR", str(tmp_path))
    monkeypatch.setattr(
        vector_service, "EMBEDDINGS_PATH", str(tmp_path / "embeddings.npy")
    )
    monkeypatch.setattr(
        vector_service, "METADATA_PATH", str(tmp_path / "metadata.json")
    )
    return tmp_path


@pytest.fixture
def client():
    return TestClient(app)
