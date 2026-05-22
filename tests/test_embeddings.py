from rag_app.embeddings import DeterministicEmbedding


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
