from pydantic import BaseModel, ConfigDict
from datetime import date, datetime
from typing import Optional

class AcknowledgmentBase(BaseModel):
    po_number: str
    ack_code: str
    ack_date: date
    promise_date: Optional[date] = None
    acknowledged_qty: Optional[int] = None

class AcknowledgmentCreate(AcknowledgmentBase):
    pass

class AcknowledgmentResponse(AcknowledgmentBase):
    id: int
    order_id: int
    status: str
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)