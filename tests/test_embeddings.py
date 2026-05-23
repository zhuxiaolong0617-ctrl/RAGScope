import httpx
import pytest
import json

from rag_app.embeddings import DeterministicEmbedding, OpenAICompatibleEmbedding


def test_deterministic_embedding_returns_fixed_dimension_vectors():
    embedding = DeterministicEmbedding(dimensions=6)

    vectors = embedding.embed_documents(["rag", "retrieval"])

    assert len(vectors) == 2
    assert all(len(vector) == 6 for vector in vectors)


def test_deterministic_embedding_returns_same_vector_for_same_text():
    embedding = DeterministicEmbedding(dimensions=8)

    first = embedding.embed_query("same text")
    second = embedding.embed_query("same text")

    assert first == second


def test_deterministic_embedding_separates_different_texts():
    embedding = DeterministicEmbedding(dimensions=8)

    first = embedding.embed_query("apple")
    second = embedding.embed_query("rocket")

    assert first != second


def test_openai_compatible_embedding_posts_documents_and_parses_vectors():
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(
            200,
            json={
                "data": [
                    {"embedding": [0.1, 0.2]},
                    {"embedding": [0.3, 0.4]},
                ]
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    embedding = OpenAICompatibleEmbedding(
        base_url="https://example.test/v1",
        api_key="secret",
        model="text-embedding-v4",
        http_client=client,
    )

    vectors = embedding.embed_documents(["hello", "world"])

    assert vectors == [[0.1, 0.2], [0.3, 0.4]]
    assert str(requests[0].url) == "https://example.test/v1/embeddings"
    assert requests[0].headers["authorization"] == "Bearer secret"
    assert requests[0].read() == (
        b'{"model":"text-embedding-v4","input":["hello","world"]}'
    )


def test_openai_compatible_embedding_batches_document_requests():
    request_bodies: list[bytes] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = request.read()
        request_bodies.append(body)
        payload = json.loads(body)
        offset = len(request_bodies) * 10
        embeddings = [[float(offset + index)] for index, _ in enumerate(payload["input"])]
        return httpx.Response(
            200,
            json={"data": [{"embedding": vector} for vector in embeddings]},
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    embedding = OpenAICompatibleEmbedding(
        base_url="https://example.test/v1",
        api_key="secret",
        model="text-embedding-v4",
        batch_size=10,
        http_client=client,
    )

    vectors = embedding.embed_documents([f"text {index}" for index in range(12)])

    assert len(request_bodies) == 2
    assert b'"text 9"' in request_bodies[0]
    assert b'"text 10"' not in request_bodies[0]
    assert b'"text 10"' in request_bodies[1]
    assert vectors[:2] == [[10.0], [11.0]]
    assert vectors[-2:] == [[20.0], [21.0]]


def test_openai_compatible_embedding_embeds_single_query():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": [{"embedding": [0.5, 0.6]}]})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    embedding = OpenAICompatibleEmbedding(
        base_url="https://example.test/v1/",
        api_key="secret",
        model="text-embedding-v4",
        http_client=client,
    )

    assert embedding.embed_query("hello") == [0.5, 0.6]


def test_openai_compatible_embedding_raises_for_api_errors():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": {"message": "bad key"}})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    embedding = OpenAICompatibleEmbedding(
        base_url="https://example.test/v1",
        api_key="secret",
        model="text-embedding-v4",
        http_client=client,
    )

    with pytest.raises(RuntimeError, match="Embedding API request failed"):
        embedding.embed_query("hello")
