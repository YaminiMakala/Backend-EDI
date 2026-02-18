from sqlalchemy import Column, Integer, String, Numeric, DateTime, Date, ForeignKey, JSON, Text, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class Order(Base):
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True, index=True)
    po_number = Column(String(50), unique=True, nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("partners.id"), nullable=False)
    business_unit = Column(String(100))
    order_date = Column(Date, nullable=False)
    total_amount = Column(Numeric(10, 2), default=0)
    status = Column(String(20), default="pending")  # pending, acknowledged, shipped, invoiced
    industry = Column(String(50))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships - FIXED: Added the missing 'partner' relationship
    partner = relationship("Partner", back_populates="orders")
    line_items = relationship("OrderLine", back_populates="order", cascade="all, delete-orphan")
    acknowledgments = relationship("Acknowledgment", back_populates="order")
    shipments = relationship("Shipment", back_populates="order")
    invoices = relationship("Invoice", back_populates="order")

class OrderLine(Base):
    __tablename__ = "order_lines"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    line_number = Column(Integer, nullable=False)
    sku = Column(String(50), nullable=False, index=True)
    upc = Column(String(50))
    description = Column(Text)
    quantity_ordered = Column(Integer, nullable=False)
    quantity_acknowledged = Column(Integer, default=0)
    quantity_shipped = Column(Integer, default=0)
    quantity_backordered = Column(Integer, default=0)
    uom = Column(String(10))  # EA, CA, LB, etc.
    unit_price = Column(Numeric(10, 2), nullable=False)
    line_total = Column(Numeric(10, 2), nullable=False)
    
    order = relationship("Order", back_populates="line_items")
