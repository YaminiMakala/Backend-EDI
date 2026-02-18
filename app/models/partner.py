from sqlalchemy import Column, Integer, String, Numeric, DateTime, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class Partner(Base):
    __tablename__ = "partners"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    industry = Column(String(50))
    partner_type = Column(String(20))  # customer, supplier
    duns_number = Column(String(20), unique=True, nullable=True)
    edi_id = Column(String(50))
    sla_percent = Column(Numeric(5, 2), default=99.5)
    avg_response_time = Column(Integer, nullable=True)  # in ms
    is_active = Column(Boolean, default=True, nullable=False)  # Add nullable=False
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationship - FIXED: back_populates matches exactly
    orders = relationship("Order", back_populates="partner")