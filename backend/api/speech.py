import logging
from typing import Annotated

from av.error import InvalidDataError
from fastapi import APIRouter, File, HTTPException, UploadFile

from services.speech_service import speech_to_text


router = APIRouter()
logger = logging.getLogger(__name__)
MAX_AUDIO_BYTES = 8 * 1024 * 1024


@router.post("/speech")
def speech(file: Annotated[UploadFile, File()]):
    if not file.size:
        raise HTTPException(status_code=400, detail="Record some audio first.")
    if file.size > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="Audio clips can be up to 8 MB.")

    try:
        return {"text": speech_to_text(file.file)}
    except (InvalidDataError, ValueError, EOFError) as error:
        raise HTTPException(status_code=400, detail="This audio could not be read.") from error
    except Exception as error:
        logger.error("Transcription failed (%s)", type(error).__name__)
        raise HTTPException(status_code=503, detail="Voice transcription is unavailable.") from error
