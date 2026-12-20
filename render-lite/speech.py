from fastapi import APIRouter, HTTPException
router = APIRouter()
@router.post("/speech")
def speech():
    raise HTTPException(501, "Voice input uses browser speech recognition in this deployment.")
