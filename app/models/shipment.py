from sqlalchemy import Column, Integer, String, DateTime, Date, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class Shipment(Base):
    __tablename__ = "shipments"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    po_number = Column(String(50), nullable=False, index=True)
    shipment_id = Column(String(50), unique=True, nullable=False)
    shipment_type = Column(String(20))  # full, partial
    shipped_date = Column(DateTime, nullable=False)
    estimated_arrival = Column(Date)
    carrier = Column(String(100))
    carrier_code = Column(String(20))
    bol_number = Column(String(50))
    status = Column(String(20), default="in_transit")
    raw_edi = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    order = relationship("Order", back_populates="shipments")
    pallets = relationship("ShipmentPallet", back_populates="shipment", cascade="all, delete-orphan")
    items = relationship("ShipmentItem", back_populates="shipment", cascade="all, delete-orphan")

class ShipmentPallet(Base):
    __tablename__ = "shipment_pallets"
    
    id = Column(Integer, primary_key=True, index=True)
    shipment_id = Column(Integer, ForeignKey("shipments.id", ondelete="CASCADE"), nullable=False)
    sscc = Column(String(50), unique=True, nullable=False)
    pallet_type = Column(String(50))
    tier_count = Column(Integer, default=1)
    
    shipment = relationship("Shipment", back_populates="pallets")

class ShipmentItem(Base):
    __tablename__ = "shipment_items"
    
    id = Column(Integer, primary_key=True, index=True)
    shipment_id = Column(Integer, ForeignKey("shipments.id", ondelete="CASCADE"), nullable=False)
    order_line_id = Column(Integer, ForeignKey("order_lines.id"), nullable=False)
    sku = Column(String(50), nullable=False)
    quantity_shipped = Column(Integer, nullable=False)
    uom = Column(String(10))
    
    shipment = relationship("Shipment", back_populates="items")
    order_line = relationship("OrderLine")