from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import date, datetime
from app.api import deps
from app.models.order import Order
from app.models.acknowledgment import Acknowledgment
from app.models.shipment import Shipment, ShipmentPallet, ShipmentItem
from app.models.invoice import Invoice
from app.models.po_change import POChange
from app.models.payment import Payment
from app.services.edi_generator import (
    generate_855_edi, generate_856_edi, generate_810_edi,
    generate_860_edi, generate_820_edi
)

router = APIRouter()

# ==================== 855 ACKNOWLEDGMENT ====================

class AcknowledgmentRequest(BaseModel):
    po_number: str
    ack_code: str  # AC=Accepted, RE=Rejected, etc.
    ack_date: date
    promise_date: Optional[date] = None
    acknowledged_qty: Optional[int] = None
    message: Optional[str] = None

@router.post("/855")
def generate_855(
    request: AcknowledgmentRequest,
    db: Session = Depends(deps.get_db)
):
    """Generate 855 Acknowledgment and save to database"""
    
    # STEP 1: Find the order by PO number
    order = db.query(Order).filter(Order.po_number == request.po_number).first()
    if not order:
        raise HTTPException(status_code=404, detail=f"Order {request.po_number} not found")
    
    # STEP 2: Generate EDI 855 content
    edi_content = generate_855_edi(order, request)
    
    # STEP 3: Save acknowledgment to database
    db_ack = Acknowledgment(
        order_id=order.id,
        po_number=request.po_number,
        ack_code=request.ack_code,
        ack_date=request.ack_date,
        promise_date=request.promise_date,
        acknowledged_qty=request.acknowledged_qty,
        raw_edi=edi_content,
        status="sent"
    )
    db.add(db_ack)
    
    # STEP 4: Update order status
    order.status = "acknowledged"
    
    db.commit()
    db.refresh(db_ack)
    
    return {
        "message": "855 Acknowledgment generated and saved",
        "po_number": request.po_number,
        "acknowledgment_id": db_ack.id,
        "edi": edi_content
    }


# ==================== 856 SHIP NOTICE ====================

class ShipmentPalletRequest(BaseModel):
    sscc: str
    pallet_type: Optional[str] = None
    tier_count: int = 1

class ShipmentItemRequest(BaseModel):
    sku: str
    quantity_shipped: int
    uom: str
    order_line_id: Optional[int] = None

class ShipmentRequest(BaseModel):
    po_number: str
    shipment_id: str
    shipment_type: str  # full, partial
    shipped_date: datetime
    estimated_arrival: Optional[date] = None
    carrier: str
    carrier_code: Optional[str] = None
    bol_number: Optional[str] = None
    pallets: List[ShipmentPalletRequest] = []
    items: List[ShipmentItemRequest]

@router.post("/856")
def generate_856(
    request: ShipmentRequest,
    db: Session = Depends(deps.get_db)
):
    """Generate 856 Ship Notice and save to database"""
    
    # STEP 1: Find the order
    order = db.query(Order).filter(Order.po_number == request.po_number).first()
    if not order:
        raise HTTPException(status_code=404, detail=f"Order {request.po_number} not found")
    
    # STEP 2: Generate EDI 856 content
    edi_content = generate_856_edi(order, request)
    
    # STEP 3: Save shipment to database
    db_shipment = Shipment(
        order_id=order.id,
        po_number=request.po_number,
        shipment_id=request.shipment_id,
        shipment_type=request.shipment_type,
        shipped_date=request.shipped_date,
        estimated_arrival=request.estimated_arrival,
        carrier=request.carrier,
        carrier_code=request.carrier_code,
        bol_number=request.bol_number,
        raw_edi=edi_content,
        status="in_transit"
    )
    db.add(db_shipment)
    db.flush()  # Get ID without committing
    
    # STEP 4: Save pallets
    for pallet in request.pallets:
        db_pallet = ShipmentPallet(
            shipment_id=db_shipment.id,
            sscc=pallet.sscc,
            pallet_type=pallet.pallet_type,
            tier_count=pallet.tier_count
        )
        db.add(db_pallet)
    
    # STEP 5: Save shipment items
    for item in request.items:
        db_item = ShipmentItem(
            shipment_id=db_shipment.id,
            sku=item.sku,
            quantity_shipped=item.quantity_shipped,
            uom=item.uom,
            order_line_id=item.order_line_id
        )
        db.add(db_item)
        
        # Update order line shipped quantity
        if item.order_line_id:
            from app.models.order import OrderLine
            order_line = db.query(OrderLine).filter(OrderLine.id == item.order_line_id).first()
            if order_line:
                order_line.quantity_shipped += item.quantity_shipped
                order_line.quantity_backordered = order_line.quantity_ordered - order_line.quantity_shipped
    
    # STEP 6: Update order status
    order.status = "shipped"
    
    db.commit()
    db.refresh(db_shipment)
    
    return {
        "message": "856 Ship Notice generated and saved",
        "po_number": request.po_number,
        "shipment_id": db_shipment.id,
        "edi": edi_content
    }


# ==================== 810 INVOICE ====================

class AllowanceRequest(BaseModel):
    type: str
    amount: float
    reference: Optional[str] = None

class InvoiceRequest(BaseModel):
    po_number: str
    invoice_number: str
    invoice_date: date
    terms: str = "Net 30"
    subtotal: float
    tax: float = 0
    allowances: List[AllowanceRequest] = []

@router.post("/810")
def generate_810(
    request: InvoiceRequest,
    db: Session = Depends(deps.get_db)
):
    """Generate 810 Invoice and save to database"""
    
    # STEP 1: Find the order
    order = db.query(Order).filter(Order.po_number == request.po_number).first()
    if not order:
        raise HTTPException(status_code=404, detail=f"Order {request.po_number} not found")
    
    # Calculate total with allowances
    total_allowances = sum(a.amount for a in request.allowances)
    total = request.subtotal + request.tax - total_allowances
    
    # STEP 2: Generate EDI 810 content
    edi_content = generate_810_edi(order, request, total)
    
    # STEP 3: Save invoice to database
    db_invoice = Invoice(
        order_id=order.id,
        po_number=request.po_number,
        invoice_number=request.invoice_number,
        invoice_date=request.invoice_date,
        terms=request.terms,
        subtotal=request.subtotal,
        tax=request.tax,
        total=total,
        raw_edi=edi_content,
        status="generated"
    )
    db.add(db_invoice)
    
    # STEP 4: Update order status
    order.status = "invoiced"
    
    db.commit()
    db.refresh(db_invoice)
    
    return {
        "message": "810 Invoice generated and saved",
        "po_number": request.po_number,
        "invoice_id": db_invoice.id,
        "invoice_number": request.invoice_number,
        "total": float(total),
        "edi": edi_content
    }


# ==================== 860 PO CHANGE REQUEST ====================

class LineChange(BaseModel):
    line_number: int
    field: str  # quantity, price, uom, etc.
    old_value: str
    new_value: str

class POChangeRequest(BaseModel):
    po_number: str
    change_reason: str
    effective_date: date
    line_changes: List[LineChange]
    notes: Optional[str] = None

@router.post("/860")
def generate_860(
    request: POChangeRequest,
    db: Session = Depends(deps.get_db)
):
    """Generate 860 Purchase Order Change Request and save to database"""
    
    # STEP 1: Find the order
    order = db.query(Order).filter(Order.po_number == request.po_number).first()
    if not order:
        raise HTTPException(status_code=404, detail=f"Order {request.po_number} not found")
    
    # STEP 2: Generate EDI 860 content
    edi_content = generate_860_edi(order, request)
    
    # STEP 3: Save change request to database
    db_change = POChange(
        order_id=order.id,
        po_number=request.po_number,
        change_reason=request.change_reason,
        line_changes=[lc.dict() for lc in request.line_changes],
        raw_edi=edi_content,
        status="sent"
    )
    db.add(db_change)
    
    # STEP 4: Update order status if needed
    if order.status not in ["changed", "invoiced", "paid"]:
        order.status = "changed"
    
    db.commit()
    db.refresh(db_change)
    
    return {
        "message": "860 Change Request generated and saved",
        "po_number": request.po_number,
        "change_id": db_change.id,
        "edi": edi_content
    }


# ==================== 820 PAYMENT ====================

class PaymentRequest(BaseModel):
    po_number: str
    invoice_number: str
    amount: float
    payment_date: date
    payment_method: str  # ACH, Wire, Check
    reference: Optional[str] = None

@router.post("/820")
def generate_820(
    request: PaymentRequest,
    db: Session = Depends(deps.get_db)
):
    """Generate 820 Payment Order/Remittance Advice and save to database"""
    
    # STEP 1: Find the order
    order = db.query(Order).filter(Order.po_number == request.po_number).first()
    if not order:
        raise HTTPException(status_code=404, detail=f"Order {request.po_number} not found")
    
    # STEP 2: Generate EDI 820 content
    edi_content = generate_820_edi(order, request)
    
    # STEP 3: Save payment to database
    db_payment = Payment(
        order_id=order.id,
        po_number=request.po_number,
        invoice_number=request.invoice_number,
        amount=request.amount,
        payment_date=request.payment_date,
        payment_method=request.payment_method,
        reference=request.reference,
        raw_edi=edi_content,
        status="sent"
    )
    db.add(db_payment)
    
    # STEP 4: Update order status to paid
    order.status = "paid"
    
    db.commit()
    db.refresh(db_payment)
    
    return {
        "message": "820 Payment generated and saved",
        "po_number": request.po_number,
        "payment_id": db_payment.id,
        "edi": edi_content
    }