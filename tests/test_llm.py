import json

import httpx
import pytest

from rag_app.llm import OpenAICompatibleChatModel


def test_openai_compatible_chat_model_sends_chat_completion_request():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["authorization"] = request.headers.get("authorization")
        captured["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": "模型回答"}}
                ]
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    model = OpenAICompatibleChatModel(
        base_url="https://example.test/v1",
        api_key="secret",
        model="qwen-flash",
        http_client=client,
    )

    answer = model.generate("hello prompt")

    assert answer == "模型回答"
    assert captured["url"] == "https://example.test/v1/chat/completions"
    assert captured["authorization"] == "Bearer secret"
    assert captured["body"] == {
        "model": "qwen-flash",
        "messages": [{"role": "user", "content": "hello prompt"}],
        "temperature": 0.2,
    }


def test_openai_compatible_chat_model_raises_for_api_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": {"message": "bad key"}})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    model = OpenAICompatibleChatModel(
        base_url="https://example.test/v1",
        api_key="bad",
        model="qwen-flash",
        http_client=client,
    )

    with pytest.raises(RuntimeError, match="Chat model request failed"):
        model.generate("prompt")
