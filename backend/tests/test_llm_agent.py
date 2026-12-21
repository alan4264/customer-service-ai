"""
Tests for the tool-calling loop. The OpenAI client is replaced by a fake
that returns scripted responses, so no network calls are made.
"""
import json

import pytest
from openai.types.chat import ChatCompletion

from services import llm_agent


def completion(content=None, tool_calls=None):
    """Build a real ChatCompletion object like the API would return."""
    message = {"role": "assistant", "content": content}

    if tool_calls:
        message["tool_calls"] = [
            {
                "id": f"call_{i}",
                "type": "function",
                "function": {
                    "name": name,
                    "arguments": json.dumps(arguments),
                },
            }
            for i, (name, arguments) in enumerate(tool_calls)
        ]

    return ChatCompletion.model_validate({
        "id": "chatcmpl-test",
        "object": "chat.completion",
        "created": 0,
        "model": "test-model",
        "choices": [{
            "index": 0,
            "finish_reason": "tool_calls" if tool_calls else "stop",
            "message": message,
        }],
    })


class FakeOpenAI:
    """Returns the scripted responses in order and records each request."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []
        self.chat = self
        self.completions = self

    def create(self, **kwargs):
        # Copy the messages: the agent keeps appending to the same list
        self.requests.append({**kwargs, "messages": list(kwargs["messages"])})
        return self.responses.pop(0)


@pytest.fixture
def fake_openai(monkeypatch):
    def install(*responses):
        fake = FakeOpenAI(responses)
        monkeypatch.setattr(llm_agent, "client", fake)
        return fake

    return install


def tool_messages(request):
    return [m for m in request["messages"] if m["role"] == "tool"]


def test_answers_directly_without_tools(fake_openai):
    fake = fake_openai(completion("Hello! How can I help?"))

    result = llm_agent.run_agent("hi")

    assert result["answer"] == "Hello! How can I help?"
    assert result["sources"] == []
    assert len(fake.requests) == 1
    assert fake.requests[0]["tools"] == llm_agent.TOOLS


def test_order_lookup_tool_result_is_sent_back(fake_openai):
    fake = fake_openai(
        completion(tool_calls=[(
            "order_lookup",
            {"order_number": "ORD-1001", "customer_email": "john@example.com"},
        )]),
        completion("Your headphones have shipped (TRK123456)."),
    )

    result = llm_agent.run_agent("Where is ORD-1001? I'm john@example.com")

    assert result["answer"] == "Your headphones have shipped (TRK123456)."

    # The second request carries the real database result for the tool call
    [tool_message] = tool_messages(fake.requests[1])
    assert tool_message["tool_call_id"] == "call_0"
    payload = json.loads(tool_message["content"])
    assert payload["success"] is True
    assert payload["data"]["status"] == "shipped"
    assert payload["data"]["tracking_number"] == "TRK123456"


def test_order_lookup_with_wrong_email_finds_nothing(fake_openai):
    fake = fake_openai(
        completion(tool_calls=[(
            "order_lookup",
            {"order_number": "ORD-1003", "customer_email": "john@example.com"},
        )]),
        completion("I couldn't find that order."),
    )

    llm_agent.run_agent("Show me ORD-1003")

    payload = json.loads(tool_messages(fake.requests[1])[0]["content"])
    assert payload == {
        "success": True,
        "data": {"found": False, "message": "Order not found."},
    }


def test_knowledge_base_sources_are_returned(fake_openai, monkeypatch):
    from services import rag_service

    monkeypatch.setattr(
        rag_service,
        "build_rag_context",
        lambda query: (
            "[Document 1] Returns are accepted within 30 days.",
            [{"source": "policy.pdf", "page": 4, "score": 0.87,
              "text": "Returns are accepted within 30 days."}],
        ),
    )
    fake = fake_openai(
        completion(tool_calls=[
            ("search_knowledge_base", {"query": "return policy"}),
        ]),
        completion("You can return items within 30 days."),
    )

    result = llm_agent.run_agent("What is your return policy?")

    assert result["sources"] == [
        {"filename": "policy.pdf", "page": 4, "relevance": 0.87}
    ]
    payload = json.loads(tool_messages(fake.requests[1])[0]["content"])
    assert "30 days" in payload["data"]["documents"]


def test_parallel_tool_calls_each_get_a_result(fake_openai):
    fake = fake_openai(
        completion(tool_calls=[
            ("order_lookup",
             {"order_number": "ORD-1001", "customer_email": "john@example.com"}),
            ("order_lookup",
             {"order_number": "ORD-1002", "customer_email": "john@example.com"}),
        ]),
        completion("Both orders found."),
    )

    llm_agent.run_agent("Check ORD-1001 and ORD-1002")

    results = tool_messages(fake.requests[1])
    assert [m["tool_call_id"] for m in results] == ["call_0", "call_1"]


def test_tool_failure_sends_generic_error(fake_openai, monkeypatch):
    from services import order_service

    def broken_lookup(**kwargs):
        raise RuntimeError("database is locked: /app/data/secret.db")

    monkeypatch.setattr(order_service, "lookup_order", broken_lookup)
    fake = fake_openai(
        completion(tool_calls=[(
            "order_lookup",
            {"order_number": "ORD-1001", "customer_email": "john@example.com"},
        )]),
        completion("Sorry, I couldn't check that right now."),
    )

    result = llm_agent.run_agent("Where is ORD-1001?")

    assert result["answer"] == "Sorry, I couldn't check that right now."
    content = tool_messages(fake.requests[1])[0]["content"]
    assert json.loads(content) == {
        "success": False,
        "error": "Order lookup failed.",
    }
    # Internal details never reach the model
    assert "secret.db" not in content


def test_stops_after_three_rounds_of_tool_calls(fake_openai):
    lookup = completion(tool_calls=[(
        "order_lookup",
        {"order_number": "ORD-1001", "customer_email": "john@example.com"},
    )])
    fake = fake_openai(lookup, lookup, lookup, lookup)

    with pytest.raises(RuntimeError, match="Maximum tool execution limit"):
        llm_agent.run_agent("loop forever")

    assert len(fake.requests) == 3


def test_only_last_ten_history_messages_are_sent(fake_openai):
    fake = fake_openai(completion("ok"))
    history = [
        {"role": "user" if i % 2 == 0 else "assistant", "content": f"m{i}"}
        for i in range(14)
    ]

    llm_agent.run_agent("latest", history=history)

    sent = fake.requests[0]["messages"]
    assert sent[0]["role"] == "system"
    assert [m["content"] for m in sent[1:-1]] == [f"m{i}" for i in range(4, 14)]
    assert sent[-1] == {"role": "user", "content": "latest"}
