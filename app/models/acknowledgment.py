from sqlalchemy import Column, Integer, String, Date, ForeignKey, Text, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class Acknowledgment(Base):
    __tablename__ = "acknowledgments"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    po_number = Column(String(50), nullable=False, index=True)
    ack_code = Column(String(10), nullable=False)  # AC=Accepted, RE=Rejected
    ack_date = Column(Date, nullable=False)
    promise_date = Column(Date)
    acknowledged_qty = Column(Integer)
    status = Column(String(20), default="sent")
    raw_edi = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    order = relationship("Order", back_populates="acknowledgments")