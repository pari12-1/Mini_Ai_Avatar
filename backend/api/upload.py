import logging
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from api.session import browser_session
from services.document_service import save_document


router = APIRouter()
logger = logging.getLogger(__name__)
MAX_DOCUMENT_BYTES = 10 * 1024 * 1024


@router.post("/upload")
def upload_document(
    file: Annotated[UploadFile, File()],
    session_id: Annotated[str, Depends(browser_session)],
):
    if not file.filename or not file.size:
        raise HTTPException(status_code=400, detail="Select a non-empty document.")
    if file.size > MAX_DOCUMENT_BYTES:
        raise HTTPException(status_code=413, detail="Documents can be up to 10 MB.")

    try:
        result = save_document(session_id, file)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        logger.error("Document indexing failed (%s)", type(error).__name__)
        raise HTTPException(status_code=500, detail="Could not index the document.") from error

    return {
        "success": True,
        **result,
        "message": "Document uploaded and indexed.",
    }
