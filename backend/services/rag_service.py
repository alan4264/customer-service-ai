from app.services.pdf_service import process_pdf
from app.services.embedding_service import generate_embeddings
from app.services.vector_service import add_documents, search_documents


def ingest_pdf(file_path: str, filename: str):
    """
    Process a PDF and store its chunks and embeddings.
    """
    chunks = process_pdf(file_path)

    if not chunks:
        raise ValueError("No extractable text found in PDF")

    texts = [chunk["text"] for chunk in chunks]

    embeddings = generate_embeddings(texts)

    documents = [
        {
            **chunk,
            "source": filename
        }
        for chunk in chunks
    ]

    add_documents(documents, embeddings)

    return {
        "filename": filename,
        "chunks_created": len(documents)
    }


def retrieve_context(question: str, top_k: int = 3):
    """
    Retrieve relevant document chunks for a question.
    """
    query_embedding = generate_embeddings([question])[0]

    results = search_documents(
        query_embedding,
        top_k=top_k
    )

    return results


def build_rag_context(question: str, top_k: int = 3):
    """
    Format retrieved documents for the LLM.
    """
    results = retrieve_context(question, top_k)

    if not results:
        return "No relevant documents were found.", []

    context_parts = []

    for i, result in enumerate(results, start=1):
        context_parts.append(
            f"[Document {i}]\n"
            f"Source: {result['source']}\n"
            f"Page: {result['page']}\n"
            f"Content: {result['text']}"
        )

    return "\n\n".join(context_parts), results
