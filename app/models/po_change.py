from sqlalchemy import Column, Integer, String, ForeignKey, JSON, DateTime, Text
from sqlalchemy.sql import func
from app.core.database import Base

class POChange(Base):
    __tablename__ = "po_changes"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    po_number = Column(String(50), nullable=False, index=True)
    change_reason = Column(String(100))
    line_changes = Column(JSON)  # Store changes as JSON array
    raw_edi = Column(Text)
    status = Column(String(20), default="sent")
    created_at = Column(DateTime(timezone=True), server_default=func.now())