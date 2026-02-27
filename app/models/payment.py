from sqlalchemy import Column, Integer, String, Numeric, Date, ForeignKey, Text, DateTime
from sqlalchemy.sql import func
from app.core.database import Base

class Payment(Base):
    __tablename__ = "payments"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=True)
    po_number = Column(String(50), nullable=False, index=True)
    invoice_number = Column(String(50), nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    payment_date = Column(Date, nullable=False)
    payment_method = Column(String(50))  # ACH, Wire, Check
    reference = Column(String(100))
    raw_edi = Column(Text)
    status = Column(String(20), default="sent")
    created_at = Column(DateTime(timezone=True), server_default=func.now())