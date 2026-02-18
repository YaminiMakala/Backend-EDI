from pydantic import BaseModel, ConfigDict
from datetime import date, datetime
from typing import Optional, List

class OrderLineBase(BaseModel):
    line_number: int
    sku: str
    upc: Optional[str] = None
    description: Optional[str] = None
    quantity_ordered: int
    uom: str
    unit_price: float
    line_total: float

class OrderLineCreate(OrderLineBase):
    pass

class OrderLineResponse(OrderLineBase):
    id: int
    order_id: int
    quantity_acknowledged: int = 0
    quantity_shipped: int = 0
    quantity_backordered: int = 0
    
    model_config = ConfigDict(from_attributes=True)

class OrderBase(BaseModel):
    po_number: str
    customer_id: int
    business_unit: Optional[str] = None
    order_date: date
    total_amount: float
    industry: Optional[str] = "retail_grocery"

class OrderCreate(OrderBase):
    line_items: List[OrderLineCreate]

class OrderUpdate(BaseModel):
    business_unit: Optional[str] = None
    total_amount: Optional[float] = None
    status: Optional[str] = None
    industry: Optional[str] = None

class OrderResponse(OrderBase):
    id: int
    status: str
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class OrderDetailResponse(OrderResponse):
    line_items: List[OrderLineResponse] = []
    partner: Optional[dict] = None
    
    model_config = ConfigDict(from_attributes=True)