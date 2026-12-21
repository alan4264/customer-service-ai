from openai import APIConnectionError
import httpx

from app.routers import chat


# ---------- Health ----------

def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


# ---------- Orders ----------

def test_get_order(client):
    response = client.get("/api/orders/ORD-1002")

    assert response.status_code == 200
    body = response.json()
    assert body["product_name"] == "Mechanical Keyboard"
    assert body["status"] == "processing"


def test_get_order_not_found(client):
    response = client.get("/api/orders/ORD-9999")

    assert response.status_code == 404


def test_get_customer_orders(client):
    response = client.get("/api/orders/customer/john@example.com")

    assert response.status_code == 200
    numbers = {order["order_number"] for order in response.json()}
    assert numbers == {"ORD-1001", "ORD-1002"}


def test_get_customer_orders_unknown_customer(client):
    response = client.get("/api/orders/customer/nobody@example.com")

    assert response.status_code == 404


# ---------- Chat ----------

def test_chat_returns_answer_and_saves_history(client, monkeypatch):
    calls = []

    def fake_run_agent(message, history):
        calls.append((message, list(history)))
        return {
            "answer": "Your order has shipped.",
            "sources": [
                {"filename": "policy.pdf", "page": 2, "relevance": 0.9}
            ],
        }

    monkeypatch.setattr(chat, "run_agent", fake_run_agent)

    first = client.post(
        "/api/chat", json={"session_id": "s1", "message": "Where is it?"}
    )
    second = client.post(
        "/api/chat", json={"session_id": "s1", "message": "Thanks"}
    )

    assert first.status_code == 200
    assert first.json() == {
        "session_id": "s1",
        "answer": "Your order has shipped.",
        "sources": [{"filename": "policy.pdf", "page": 2, "relevance": 0.9}],
    }
    assert second.status_code == 200

    # The second request sees the first exchange as history
    assert calls[0][1] == []
    assert calls[1][1] == [
        {"role": "user", "content": "Where is it?"},
        {"role": "assistant", "content": "Your order has shipped."},
    ]


def test_chat_sessions_are_separate(client, monkeypatch):
    histories = []

    def fake_run_agent(message, history):
        histories.append(list(history))
        return {"answer": "ok", "sources": []}

    monkeypatch.setattr(chat, "run_agent", fake_run_agent)

    client.post("/api/chat", json={"session_id": "a", "message": "hi"})
    client.post("/api/chat", json={"session_id": "b", "message": "hi"})

    assert histories == [[], []]


def test_chat_openai_failure_returns_503(client, monkeypatch):
    def failing_run_agent(message, history):
        raise APIConnectionError(
            request=httpx.Request("POST", "https://api.openai.com")
        )

    monkeypatch.setattr(chat, "run_agent", failing_run_agent)

    response = client.post(
        "/api/chat", json={"session_id": "s1", "message": "hello"}
    )

    assert response.status_code == 503


def test_chat_empty_answer_returns_500_and_is_not_saved(client, monkeypatch):
    histories = []

    def blank_run_agent(message, history):
        histories.append(list(history))
        return {"answer": "   ", "sources": []}

    monkeypatch.setattr(chat, "run_agent", blank_run_agent)

    first = client.post("/api/chat", json={"session_id": "s1", "message": "hi"})
    client.post("/api/chat", json={"session_id": "s1", "message": "hi"})

    assert first.status_code == 500
    # The failed exchange was not stored
    assert histories[1] == []


def test_chat_rejects_invalid_requests(client):
    assert client.post(
        "/api/chat", json={"session_id": "s1", "message": ""}
    ).status_code == 422
    assert client.post(
        "/api/chat", json={"message": "no session"}
    ).status_code == 422
    assert client.post(
        "/api/chat",
        json={"session_id": "s1", "message": "hi", "extra": "field"},
    ).status_code == 422


# ---------- RAG upload ----------

def test_upload_rejects_non_pdf(client):
    response = client.post(
        "/api/rag/upload",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )

    assert response.status_code == 400


def test_upload_rejects_wrong_content_type(client):
    response = client.post(
        "/api/rag/upload",
        files={"file": ("fake.pdf", b"hello", "text/plain")},
    )

    assert response.status_code == 400


def test_upload_rejects_empty_pdf(client):
    response = client.post(
        "/api/rag/upload",
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )

    assert response.status_code == 400
