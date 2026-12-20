import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from openai import OpenAIError

from services.llm_agent import run_agent
from services.conversation_service import (
    get_history,
    save_message
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["AI Chat"])


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=4000)


class Source(BaseModel):
    filename: str
    page: int
    relevance: float


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    # Documents the answer drew on (empty when no document search was used)
    sources: list[Source] = []


@router.post("", response_model=ChatResponse)
def chat(request: ChatRequest):

    try:
        history = get_history(request.session_id)

        result = run_agent(
            message=request.message,
            history=history
        )

        answer = result["answer"]

        if not answer.strip():
            raise ValueError("Empty AI response")

        # Save successful conversation messages
        save_message(
            request.session_id,
            "user",
            request.message
        )

        save_message(
            request.session_id,
            "assistant",
            answer
        )

        return ChatResponse(
            session_id=request.session_id,
            answer=answer,
            sources=result.get("sources", [])
        )

    except OpenAIError:
        logger.exception("OpenAI request failed")
        raise HTTPException(
            status_code=503,
            detail="AI service is temporarily unavailable."
        )

    except (ValueError, RuntimeError):
        logger.exception("Chat request could not be processed")
        raise HTTPException(
            status_code=500,
            detail="Unable to process your request."
        )

    except Exception:
        logger.exception("Unexpected error in chat endpoint")
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred."
        )
