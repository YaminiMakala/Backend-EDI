from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional

class PartnerBase(BaseModel):
    name: str
    industry: str
    partner_type: str
    duns_number: Optional[str] = None
    edi_id: Optional[str] = None
    sla_percent: float = 99.5
    is_active: Optional[bool] = True  # ← Changed to Optional with default

class PartnerCreate(PartnerBase):
    pass

class PartnerResponse(PartnerBase):
    id: int
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)