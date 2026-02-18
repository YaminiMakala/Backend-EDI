from fastapi import APIRouter, UploadFile, File, HTTPException
import chardet

router = APIRouter()

@router.post("/")
async def upload_edi(file: UploadFile = File(...)):
    """Upload and parse EDI file"""
    try:
        content = await file.read()
        encoding = chardet.detect(content)['encoding'] or 'utf-8'
        text = content.decode(encoding)
        
        # Basic EDI detection
        segments = text.count('~')
        
        return {
            "filename": file.filename,
            "size": len(content),
            "segments": segments,
            "preview": text[:500] + "..."
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
