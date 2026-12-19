import os
import json
import numpy as np

# Always store under backend/data/vector_store,
# regardless of the directory the server is started from
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE_DIR = os.path.join(BACKEND_DIR, "data", "vector_store")
EMBEDDINGS_PATH = os.path.join(STORE_DIR, "embeddings.npy")
METADATA_PATH = os.path.join(STORE_DIR, "metadata.json")


def load_store():
    """
    Load stored embeddings and metadata.
    """
    os.makedirs(STORE_DIR, exist_ok=True)

    if os.path.exists(EMBEDDINGS_PATH):
        embeddings = np.load(EMBEDDINGS_PATH)

        with open(METADATA_PATH, "r", encoding="utf-8") as f:
            metadata = json.load(f)

    else:
        embeddings = np.empty((0, 1536), dtype=np.float32)
        metadata = []

    return embeddings, metadata


def save_store(embeddings, metadata):
    """
    Save embeddings and metadata locally.
    """
    os.makedirs(STORE_DIR, exist_ok=True)

    np.save(EMBEDDINGS_PATH, embeddings)

    with open(METADATA_PATH, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)


def add_documents(chunks, new_embeddings):
    """
    Add document chunks and embeddings.
    """
    if len(chunks) != len(new_embeddings):
        raise ValueError("Chunks and embeddings count mismatch")

    if not chunks:
        return

    embeddings, metadata = load_store()

    new_vectors = np.array(new_embeddings, dtype=np.float32)

    if embeddings.shape[1] != new_vectors.shape[1]:
        raise ValueError("Embedding dimensions do not match")

    embeddings = np.vstack([embeddings, new_vectors])

    metadata.extend(chunks)

    save_store(embeddings, metadata)


def search_documents(query_embedding, top_k=3):
    """
    Retrieve the most similar document chunks
    using cosine similarity.
    """
    embeddings, metadata = load_store()

    if len(embeddings) == 0:
        return []

    query_vector = np.array(query_embedding, dtype=np.float32)

    query_norm = np.linalg.norm(query_vector)
    document_norms = np.linalg.norm(embeddings, axis=1)

    if query_norm == 0:
        raise ValueError("Query embedding cannot be zero")

    similarities = np.dot(embeddings, query_vector) / (
        document_norms * query_norm + 1e-10
    )

    top_indices = np.argsort(similarities)[::-1][:top_k]

    results = []

    for idx in top_indices:
        results.append({
            "text": metadata[idx]["text"],
            "page": metadata[idx]["page"],
            "source": metadata[idx]["source"],
            "score": float(similarities[idx])
        })

    return results
