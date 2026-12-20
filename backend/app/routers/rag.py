
import logging
import os
import tempfile

from fastapi import APIRouter, UploadFile, File, HTTPException

from services.rag_service import ingest_pdf

logger = logging.getLogger(__name__)

# Document questions are answered through /api/chat
# (the agent's search_knowledge_base tool); this router only indexes PDFs.
router = APIRouter(prefix="/api/rag", tags=["RAG"])


# Plain "def" (not async): ingest_pdf does slow blocking work (PDF parsing,
# OpenAI calls), so FastAPI runs this in a worker thread instead of
# blocking every other request.
@router.post("/upload")
def upload_document(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported"
        )

    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail="Invalid file content type"
        )

    content = file.file.read()

    if not content or len(content) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="PDF must be non-empty and no larger than 10 MB"
        )

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".pdf",
            delete=False
        ) as temp_file:
            temp_file.write(content)
            temp_path = temp_file.name

        try:
            result = ingest_pdf(temp_path, file.filename)
            return result
        finally:
            os.remove(temp_path)

    except ValueError as e:
        logger.warning("PDF rejected (%s): %s", file.filename, e)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        logger.exception("Document processing failed for %s", file.filename)
        raise HTTPException(
            status_code=500,
            detail="Document processing failed"
        )
