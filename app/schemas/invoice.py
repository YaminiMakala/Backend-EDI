from pydantic import BaseModel, ConfigDict
from datetime import date, datetime
from typing import Optional

class InvoiceBase(BaseModel):
    po_number: str
    invoice_number: str
    invoice_date: date
    terms: Optional[str] = None
    subtotal: float
    tax: float = 0
    total: float

class InvoiceCreate(InvoiceBase):
    pass

class InvoiceResponse(InvoiceBase):
    id: int
    order_id: int
    status: str
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)