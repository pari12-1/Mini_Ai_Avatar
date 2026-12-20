import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from openai import APIError, APIStatusError
from pydantic import BaseModel, StringConstraints

from api.session import browser_session
from services.document_service import search_documents
from services.llm_service import ReplyError, generate_response
from services.memory_service import save_memory, search_memory
from services.router_service import needs_web_search
from services.tts_service import text_to_speech
from services.web_service import search_web
from settings import OPENROUTER_API_KEY, TAVILY_API_KEY


router = APIRouter()
logger = logging.getLogger(__name__)


class ChatRequest(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=6000)]
    document_id: UUID | None = None


@router.post("/chat")
def chat(
    request: ChatRequest,
    response: Response,
    session_id: Annotated[str, Depends(browser_session)],
):
    if not OPENROUTER_API_KEY:
        raise HTTPException(status_code=503, detail="Chat is unavailable until OpenRouter is configured.")

    response.headers["Cache-Control"] = "no-store"
    memories = []
    document_results = []
    web_results = None

    if request.document_id:
        try:
            document_results = search_documents(session_id, str(request.document_id), request.message)
        except LookupError as error:
            raise HTTPException(status_code=404, detail=str(error)) from error
        memories = search_memory(session_id, request.message)
    elif needs_web_search(request.message):
        if not TAVILY_API_KEY:
            raise HTTPException(status_code=503, detail="Live web search is unavailable until Tavily is configured.")
        try:
            web_results = search_web(request.message)
        except Exception as error:
            logger.warning("Web search failed (%s)", type(error).__name__)
            raise HTTPException(status_code=502, detail="Live web search is temporarily unavailable.") from error
    else:
        memories = search_memory(session_id, request.message)

    try:
        result = generate_response(
            user_message=request.message,
            memories=memories,
            document_results=document_results,
            web_results=web_results,
        )
    except APIStatusError as error:
        logger.warning("OpenRouter returned status %s", error.status_code)
        if error.status_code == 429:
            raise HTTPException(status_code=429, detail="The chat provider is busy. Try again later.") from error
        raise HTTPException(status_code=502, detail="The chat provider could not complete the request.") from error
    except ReplyError as error:
        logger.warning("Chat response issue=%s", error)
        if str(error) == "filtered":
            raise HTTPException(status_code=422, detail="Please rephrase your message.") from error
        raise HTTPException(status_code=502, detail="No usable reply received. Please try again.") from error
    except ValueError as error:
        # Log the origin without recording user messages or credentials.
        import traceback
        frame = traceback.extract_tb(error.__traceback__)[-1]
        logger.error("Chat processing ValueError in %s at line %d", frame.name, frame.lineno)
        raise HTTPException(status_code=500, detail="Chat processing failed.") from error
    except APIError as error:
        logger.warning("OpenRouter request failed (%s)", type(error).__name__)
        raise HTTPException(status_code=502, detail="The chat provider could not complete the request.") from error

    audio = None
    try:
        audio = text_to_speech(result["reply"])
    except Exception as error:
        logger.warning("Speech synthesis failed (%s)", type(error).__name__)

    save_memory(session_id, request.message, result["reply"])
    return {**result, "memory": memories, "audio": audio}
