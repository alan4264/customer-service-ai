import pytest

from services import vector_service


def make_vector(*values):
    """A 1536-dimension embedding with the given leading values."""
    vector = [0.0] * 1536
    vector[:len(values)] = values
    return vector


def test_search_empty_store_returns_nothing(vector_store):
    assert vector_service.search_documents(make_vector(1.0)) == []


def test_search_ranks_by_cosine_similarity(vector_store):
    chunks = [
        {"text": "returns", "page": 1, "source": "policy.pdf"},
        {"text": "shipping", "page": 2, "source": "policy.pdf"},
        {"text": "warranty", "page": 3, "source": "faq.pdf"},
    ]
    vector_service.add_documents(chunks, [
        make_vector(1.0, 0.0),
        make_vector(0.0, 1.0),
        make_vector(0.7, 0.7),
    ])

    results = vector_service.search_documents(make_vector(1.0, 0.1), top_k=2)

    assert [r["text"] for r in results] == ["returns", "warranty"]
    assert results[0]["score"] > results[1]["score"]
    assert results[0]["source"] == "policy.pdf"
    assert results[0]["page"] == 1


def test_documents_persist_across_loads(vector_store):
    vector_service.add_documents(
        [{"text": "a", "page": 1, "source": "a.pdf"}], [make_vector(1.0)]
    )
    vector_service.add_documents(
        [{"text": "b", "page": 1, "source": "b.pdf"}], [make_vector(0.0, 1.0)]
    )

    embeddings, metadata = vector_service.load_store()

    assert embeddings.shape == (2, 1536)
    assert [m["text"] for m in metadata] == ["a", "b"]


def test_add_documents_rejects_count_mismatch(vector_store):
    with pytest.raises(ValueError):
        vector_service.add_documents(
            [{"text": "a", "page": 1, "source": "a.pdf"}], []
        )


def test_search_rejects_zero_query(vector_store):
    vector_service.add_documents(
        [{"text": "a", "page": 1, "source": "a.pdf"}], [make_vector(1.0)]
    )

    with pytest.raises(ValueError):
        vector_service.search_documents(make_vector())
