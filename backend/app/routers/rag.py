
import os
import tempfile

from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel

from app.services.rag_service import ingest_pdf
from app.services.llm_service import generate_customer_response

router = APIRouter(prefix="/rag", tags=["RAG"])


class RAGQuery(BaseModel):
    question: str


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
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

    content = await file.read()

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
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Document processing failed"
        )


@router.post("/query")
def query_documents(request: RAGQuery):
    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    try:
        return generate_customer_response(request.question)
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Failed to generate customer response"
        )
