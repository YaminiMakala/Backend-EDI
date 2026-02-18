from fastapi import APIRouter, HTTPException, UploadFile, File
from typing import Optional

router = APIRouter()

@router.post("/850")
async def receive_850(file: UploadFile = File(...)):
    """Receive and parse 850 Purchase Order"""
    content = await file.read()
    # Parse EDI logic here
    return {
        "message": "850 received",
        "filename": file.filename,
        "size": len(content)
    }

@router.post("/856")
async def receive_856(file: UploadFile = File(...)):
    """Receive and parse 856 Ship Notice"""
    content = await file.read()
    return {
        "message": "856 received",
        "filename": file.filename
    }