from pydantic import BaseModel, ConfigDict
from datetime import date, datetime
from typing import Optional, List

class ShipmentPalletBase(BaseModel):
    sscc: str
    pallet_type: Optional[str] = None
    tier_count: int = 1

class ShipmentPalletCreate(ShipmentPalletBase):
    pass

class ShipmentPalletResponse(ShipmentPalletBase):
    id: int
    shipment_id: int
    
    model_config = ConfigDict(from_attributes=True)

class ShipmentItemBase(BaseModel):
    sku: str
    quantity_shipped: int
    uom: str

class ShipmentItemCreate(ShipmentItemBase):
    order_line_id: int

class ShipmentItemResponse(ShipmentItemBase):
    id: int
    shipment_id: int
    order_line_id: int
    
    model_config = ConfigDict(from_attributes=True)

class ShipmentBase(BaseModel):
    po_number: str
    shipment_id: str
    shipment_type: str
    shipped_date: datetime
    estimated_arrival: Optional[date] = None
    carrier: Optional[str] = None
    carrier_code: Optional[str] = None
    bol_number: Optional[str] = None

class ShipmentCreate(ShipmentBase):
    pallets: List[ShipmentPalletCreate] = []
    items: List[ShipmentItemCreate] = []

class ShipmentResponse(ShipmentBase):
    id: int
    order_id: int
    status: str
    created_at: datetime
    pallets: List[ShipmentPalletResponse] = []
    items: List[ShipmentItemResponse] = []
    
    model_config = ConfigDict(from_attributes=True)