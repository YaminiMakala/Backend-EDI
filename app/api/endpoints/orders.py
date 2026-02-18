from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc, func
from typing import List, Optional
from datetime import date, datetime
from app.api import deps
from app.models.order import Order, OrderLine
from app.models.acknowledgment import Acknowledgment
from app.models.shipment import Shipment, ShipmentPallet, ShipmentItem
from app.models.invoice import Invoice
from app.models.partner import Partner
from app.schemas.order import (
    OrderResponse, OrderCreate, OrderUpdate,
    OrderLineCreate, OrderLineResponse,
    OrderDetailResponse
)

router = APIRouter()

# ==================== GET ALL ORDERS ====================

@router.get("/", response_model=List[OrderResponse])
def get_orders(
    db: Session = Depends(deps.get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    industry: Optional[str] = None,
    status: Optional[str] = None,
    customer_id: Optional[int] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None
):
    """
    Get all orders with optional filters
    - skip: Number of records to skip (pagination)
    - limit: Maximum number of records to return
    - industry: Filter by industry (retail_grocery, finance, etc.)
    - status: Filter by order status
    - customer_id: Filter by customer/partner ID
    - from_date: Filter orders from this date
    - to_date: Filter orders up to this date
    """
    query = db.query(Order)
    
    # Apply filters
    if industry:
        query = query.filter(Order.industry == industry)
    if status:
        query = query.filter(Order.status == status)
    if customer_id:
        query = query.filter(Order.customer_id == customer_id)
    if from_date:
        query = query.filter(Order.order_date >= from_date)
    if to_date:
        query = query.filter(Order.order_date <= to_date)
    
    # Order by most recent first
    query = query.order_by(desc(Order.created_at))
    
    # Apply pagination
    orders = query.offset(skip).limit(limit).all()
    
    return orders


# ==================== GET ORDER BY PO NUMBER ====================

@router.get("/{po_number}", response_model=OrderDetailResponse)
def get_order(
    po_number: str,
    db: Session = Depends(deps.get_db),
    include_line_items: bool = Query(True, description="Include line items"),
    include_partner: bool = Query(True, description="Include partner details")
):
    """
    Get order by PO number with optional related data
    - include_line_items: Include order line items
    - include_partner: Include customer/partner details
    """
    # Build query with eager loading options
    query = db.query(Order)
    
    if include_line_items:
        query = query.options(joinedload(Order.line_items))
    if include_partner:
        query = query.options(joinedload(Order.partner))
    
    order = query.filter(Order.po_number == po_number).first()
    
    if not order:
        raise HTTPException(
            status_code=404,
            detail=f"Order with PO number {po_number} not found"
        )
    
    return order


# ==================== CREATE NEW ORDER ====================

@router.post("/", response_model=OrderResponse, status_code=201)
def create_order(
    order: OrderCreate,
    db: Session = Depends(deps.get_db)
):
    """
    Create a new order with line items
    - Validates that customer exists
    - Calculates total from line items if not provided
    """
    # Check if customer exists
    customer = db.query(Partner).filter(Partner.id == order.customer_id).first()
    if not customer:
        raise HTTPException(
            status_code=404,
            detail=f"Customer with ID {order.customer_id} not found"
        )
    
    # Check if PO number already exists
    existing = db.query(Order).filter(Order.po_number == order.po_number).first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Order with PO number {order.po_number} already exists"
        )
    
    # Calculate total from line items if not provided or validate
    calculated_total = sum(item.line_total for item in order.line_items)
    if order.total_amount != calculated_total:
        # Option 1: Use calculated total
        order.total_amount = calculated_total
        # Option 2: Raise warning but still accept
        # print(f"Warning: Provided total {order.total_amount} != calculated {calculated_total}")
    
    # Create order
    db_order = Order(
        po_number=order.po_number,
        customer_id=order.customer_id,
        business_unit=order.business_unit,
        order_date=order.order_date,
        total_amount=order.total_amount,
        industry=order.industry or "retail_grocery",
        status="pending"
    )
    db.add(db_order)
    db.flush()  # Get ID without committing
    
    # Create line items
    for item in order.line_items:
        db_line = OrderLine(
            order_id=db_order.id,
            line_number=item.line_number,
            sku=item.sku,
            upc=item.upc,
            description=item.description,
            quantity_ordered=item.quantity_ordered,
            uom=item.uom,
            unit_price=item.unit_price,
            line_total=item.line_total
        )
        db.add(db_line)
    
    db.commit()
    db.refresh(db_order)
    
    return db_order


# ==================== UPDATE ORDER ====================

@router.put("/{po_number}", response_model=OrderResponse)
def update_order(
    po_number: str,
    order_update: OrderUpdate,
    db: Session = Depends(deps.get_db)
):
    """
    Update an existing order
    - Only updates provided fields
    - Status can be updated here
    """
    db_order = db.query(Order).filter(Order.po_number == po_number).first()
    if not db_order:
        raise HTTPException(
            status_code=404,
            detail=f"Order with PO number {po_number} not found"
        )
    
    # Update only provided fields
    update_data = order_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_order, field, value)
    
    db.commit()
    db.refresh(db_order)
    
    return db_order


# ==================== DELETE ORDER ====================

@router.delete("/{po_number}", status_code=204)
def delete_order(
    po_number: str,
    db: Session = Depends(deps.get_db),
    force: bool = Query(False, description="Force delete even if linked documents exist")
):
    """
    Delete an order
    - If force=False, only deletes if no linked documents exist
    - If force=True, deletes order and all linked documents
    """
    db_order = db.query(Order).filter(Order.po_number == po_number).first()
    if not db_order:
        raise HTTPException(
            status_code=404,
            detail=f"Order with PO number {po_number} not found"
        )
    
    # Check for linked documents if not force
    if not force:
        ack_count = db.query(Acknowledgment).filter(
            Acknowledgment.po_number == po_number
        ).count()
        ship_count = db.query(Shipment).filter(
            Shipment.po_number == po_number
        ).count()
        inv_count = db.query(Invoice).filter(
            Invoice.po_number == po_number
        ).count()
        
        if ack_count > 0 or ship_count > 0 or inv_count > 0:
            raise HTTPException(
                status_code=400,
                detail="Cannot delete order with linked documents. Use force=true to delete all."
            )
    
    # Delete order (cascade will handle line items)
    db.delete(db_order)
    db.commit()
    
    return None


# ==================== GET LINKED DOCUMENTS ====================

@router.get("/{po_number}/linked-documents")
def get_linked_documents(
    po_number: str,
    db: Session = Depends(deps.get_db),
    include_edi: bool = Query(False, description="Include full EDI content")
):
    """
    Get all documents linked to this PO number
    - Returns all 855, 856, 810 documents
    - Shows document marriage via PO number
    - Optionally includes full EDI content
    """
    # Get order
    order = db.query(Order).filter(Order.po_number == po_number).first()
    if not order:
        raise HTTPException(status_code=404, detail=f"Order {po_number} not found")
    
    # Get customer details
    customer = db.query(Partner).filter(Partner.id == order.customer_id).first()
    
    # Get all related documents
    acknowledgments = db.query(Acknowledgment).filter(
        Acknowledgment.po_number == po_number
    ).order_by(Acknowledgment.ack_date.desc()).all()
    
    shipments = db.query(Shipment).filter(
        Shipment.po_number == po_number
    ).order_by(Shipment.shipped_date.desc()).all()
    
    invoices = db.query(Invoice).filter(
        Invoice.po_number == po_number
    ).order_by(Invoice.created_at.desc()).all()
    
    # Get line items
    line_items = db.query(OrderLine).filter(
        OrderLine.order_id == order.id
    ).order_by(OrderLine.line_number).all()
    
    # Format response
    response = {
        "po_number": po_number,
        "order": {
            "id": order.id,
            "po_number": order.po_number,
            "customer": {
                "id": customer.id if customer else None,
                "name": customer.name if customer else None,
                "duns_number": customer.duns_number if customer else None
            },
            "order_date": order.order_date.isoformat() if order.order_date else None,
            "total_amount": float(order.total_amount) if order.total_amount else 0,
            "status": order.status,
            "industry": order.industry,
            "created_at": order.created_at.isoformat() if order.created_at else None
        },
        "line_items": [
            {
                "line_number": item.line_number,
                "sku": item.sku,
                "upc": item.upc,
                "description": item.description,
                "quantity_ordered": item.quantity_ordered,
                "quantity_acknowledged": item.quantity_acknowledged,
                "quantity_shipped": item.quantity_shipped,
                "quantity_backordered": item.quantity_backordered,
                "uom": item.uom,
                "unit_price": float(item.unit_price),
                "line_total": float(item.line_total)
            } for item in line_items
        ],
        "acknowledgments": [
            {
                "id": a.id,
                "po_number": a.po_number,
                "ack_code": a.ack_code,
                "ack_date": a.ack_date.isoformat() if a.ack_date else None,
                "promise_date": a.promise_date.isoformat() if a.promise_date else None,
                "acknowledged_qty": a.acknowledged_qty,
                "status": a.status,
                "created_at": a.created_at.isoformat() if a.created_at else None,
                "edi": a.raw_edi if include_edi else None,
                "edi_preview": a.raw_edi[:200] + "..." if a.raw_edi and len(a.raw_edi) > 200 and not include_edi else None
            } for a in acknowledgments
        ],
        "shipments": [
            {
                "id": s.id,
                "po_number": s.po_number,
                "shipment_id": s.shipment_id,
                "shipment_type": s.shipment_type,
                "shipped_date": s.shipped_date.isoformat() if s.shipped_date else None,
                "estimated_arrival": s.estimated_arrival.isoformat() if s.estimated_arrival else None,
                "carrier": s.carrier,
                "bol_number": s.bol_number,
                "status": s.status,
                "created_at": s.created_at.isoformat() if s.created_at else None,
                "pallet_count": len(s.pallets),
                "item_count": len(s.items),
                "pallets": [
                    {
                        "sscc": p.sscc,
                        "pallet_type": p.pallet_type,
                        "tier_count": p.tier_count
                    } for p in s.pallets
                ],
                "items": [
                    {
                        "sku": i.sku,
                        "quantity_shipped": i.quantity_shipped,
                        "uom": i.uom
                    } for i in s.items
                ],
                "edi": s.raw_edi if include_edi else None,
                "edi_preview": s.raw_edi[:200] + "..." if s.raw_edi and len(s.raw_edi) > 200 and not include_edi else None
            } for s in shipments
        ],
        "invoices": [
            {
                "id": i.id,
                "po_number": i.po_number,
                "invoice_number": i.invoice_number,
                "invoice_date": i.invoice_date.isoformat() if i.invoice_date else None,
                "terms": i.terms,
                "subtotal": float(i.subtotal) if i.subtotal else 0,
                "tax": float(i.tax) if i.tax else 0,
                "total": float(i.total) if i.total else 0,
                "status": i.status,
                "created_at": i.created_at.isoformat() if i.created_at else None,
                "edi": i.raw_edi if include_edi else None,
                "edi_preview": i.raw_edi[:200] + "..." if i.raw_edi and len(i.raw_edi) > 200 and not include_edi else None
            } for i in invoices
        ],
        "document_summary": {
            "has_855": len(acknowledgments) > 0,
            "has_856": len(shipments) > 0,
            "has_810": len(invoices) > 0,
            "855_count": len(acknowledgments),
            "856_count": len(shipments),
            "810_count": len(invoices),
            "total_documents": len(acknowledgments) + len(shipments) + len(invoices)
        },
        "timeline": generate_timeline(order, acknowledgments, shipments, invoices)
    }
    
    return response


# ==================== HELPER FUNCTION ====================

def generate_timeline(order, acknowledgments, shipments, invoices):
    """Generate a chronological timeline of all events"""
    timeline = []
    
    # Order creation
    if order.created_at:
        timeline.append({
            "date": order.created_at.isoformat(),
            "type": "ORDER_CREATED",
            "document": "850",
            "description": f"Purchase Order {order.po_number} created",
            "status": order.status
        })
    
    # Acknowledgments
    for ack in acknowledgments:
        if ack.created_at:
            timeline.append({
                "date": ack.created_at.isoformat(),
                "type": "ACKNOWLEDGMENT",
                "document": "855",
                "description": f"Acknowledgment {ack.ack_code} sent",
                "status": ack.status,
                "details": {
                    "ack_code": ack.ack_code,
                    "promise_date": ack.promise_date.isoformat() if ack.promise_date else None
                }
            })
    
    # Shipments
    for ship in shipments:
        if ship.shipped_date:
            timeline.append({
                "date": ship.shipped_date.isoformat(),
                "type": "SHIPMENT",
                "document": "856",
                "description": f"Shipment {ship.shipment_id} - {ship.shipment_type}",
                "status": ship.status,
                "details": {
                    "carrier": ship.carrier,
                    "bol": ship.bol_number,
                    "items": len(ship.items)
                }
            })
    
    # Invoices
    for inv in invoices:
        if inv.created_at:
            timeline.append({
                "date": inv.created_at.isoformat(),
                "type": "INVOICE",
                "document": "810",
                "description": f"Invoice {inv.invoice_number} generated",
                "status": inv.status,
                "details": {
                    "total": float(inv.total),
                    "terms": inv.terms
                }
            })
    
    # Sort by date
    timeline.sort(key=lambda x: x["date"], reverse=True)
    return timeline


# ==================== ORDER LINES ENDPOINTS ====================

@router.get("/{order_id}/lines", response_model=List[OrderLineResponse])
def get_order_lines(
    order_id: int,
    db: Session = Depends(deps.get_db)
):
    """Get all line items for an order"""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    return order.line_items


@router.post("/{order_id}/lines", response_model=OrderLineResponse)
def add_order_line(
    order_id: int,
    line: OrderLineCreate,
    db: Session = Depends(deps.get_db)
):
    """Add a new line item to an order"""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    db_line = OrderLine(
        order_id=order_id,
        **line.dict()
    )
    db.add(db_line)
    
    # Update order total
    order.total_amount += line.line_total
    
    db.commit()
    db.refresh(db_line)
    
    return db_line


# ==================== ORDER STATISTICS ====================

@router.get("/stats/summary")
def get_order_statistics(
    db: Session = Depends(deps.get_db),
    industry: Optional[str] = None,
    days: int = Query(30, description="Number of days to look back")
):
    """Get order statistics for dashboard"""
    from sqlalchemy import func
    from datetime import timedelta
    
    cutoff_date = datetime.now() - timedelta(days=days)
    
    # Base query
    query = db.query(Order)
    if industry:
        query = query.filter(Order.industry == industry)
    
    # Total orders
    total_orders = query.count()
    
    # Orders in last N days
    recent_orders = query.filter(Order.created_at >= cutoff_date).count()
    
    # Orders by status
    status_counts = query.with_entities(
        Order.status, func.count(Order.status)
    ).group_by(Order.status).all()
    
    # Total value
    total_value = query.with_entities(
        func.sum(Order.total_amount)
    ).scalar() or 0
    
    # Average order value
    avg_value = total_value / total_orders if total_orders > 0 else 0
    
    return {
        "total_orders": total_orders,
        "recent_orders": recent_orders,
        "total_value": float(total_value),
        "average_value": float(avg_value),
        "status_breakdown": [
            {"status": status, "count": count}
            for status, count in status_counts
        ],
        "period_days": days
    }