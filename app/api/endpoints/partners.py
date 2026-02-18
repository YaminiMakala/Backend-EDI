from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from app.api import deps
from app.models.partner import Partner
from pydantic import BaseModel

router = APIRouter()

class PartnerResponse(BaseModel):
    id: int
    name: str
    industry: str
    is_active: bool

@router.get("/", response_model=List[PartnerResponse])
def get_partners(db: Session = Depends(deps.get_db)):
    """Get all partners"""
    return db.query(Partner).all()