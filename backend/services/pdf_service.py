import fitz


def extract_pdf_text(file_path: str) -> list[dict]:
    """
    Extract text from a PDF.
    Returns text with page metadata.
    """
    pages = []

    with fitz.open(file_path) as pdf:
        for page_number, page in enumerate(pdf, start=1):
            text = page.get_text("text").strip()

            if text:
                pages.append({
                    "page": page_number,
                    "text": text
                })

    return pages


def chunk_text(
    text: str,
    chunk_size: int = 800,
    overlap: int = 150
) -> list[str]:
    """
    Split text into overlapping chunks.
    """
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunk size or overlap")

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == len(text):
            break

        start = end - overlap

    return chunks


def process_pdf(file_path: str) -> list[dict]:
    """
    Extract and chunk a PDF while preserving page metadata.
    """
    pages = extract_pdf_text(file_path)

    results = []

    for page in pages:
        chunks = chunk_text(page["text"])

        for chunk in chunks:
            results.append({
                "text": chunk,
                "page": page["page"]
            })

    return results
