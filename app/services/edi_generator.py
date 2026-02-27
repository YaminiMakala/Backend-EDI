from datetime import datetime
from app.models.order import Order

def generate_855_edi(order, request):
    """Generate X12 855 EDI content"""
    
    # Format date: YYYYMMDD
    ack_date = request.ack_date.strftime("%Y%m%d")
    promise_date = request.promise_date.strftime("%Y%m%d") if request.promise_date else ack_date
    
    # Create EDI segments
    isa = f"ISA*00*    *00*    *08*SENDER    *ZZ*RECEIVER    *{ack_date}*0801*U*00401*000000001*0*P*"
    gs = f"GS*PR*SENDER*RECEIVER*{ack_date}*0801*1*X*004010"
    st = "ST*855*0001"
    bak = f"BAK*00*{request.ack_code}*{order.po_number}*{ack_date}"
    
    # Add line items (simplified)
    lines = []
    for line in order.line_items:
        lines.append(f"PO1*{line.line_number}*{line.quantity_ordered}*{line.uom}*{line.unit_price}*PE")
        if request.acknowledged_qty:
            lines.append(f"ACK*{request.ack_code}*{line.quantity_ordered}*{line.uom}")
    
    ctt = f"CTT*{len(order.line_items)}"
    se = f"SE*{5 + len(lines)}*0001"
    ge = "GE*1*1"
    iea = "IEA*1*000000001"
    
    # Combine all segments
    edi_parts = [isa, gs, st, bak] + lines + [ctt, se, ge, iea]
    return "\n".join(edi_parts)


def generate_856_edi(order, request):
    """Generate X12 856 ASN EDI content"""
    
    ship_date = request.shipped_date.strftime("%Y%m%d")
    ship_time = request.shipped_date.strftime("%H%M")
    
    # Header
    isa = f"ISA*00*    *00*    *08*SENDER    *ZZ*RECEIVER    *{ship_date}*{ship_time}*U*00501*000007923*0*P*"
    gs = f"GS*SH*SENDER*RECEIVER*{ship_date}*{ship_time}*7923*X*005010"
    st = "ST*856*59773"
    bsn = f"BSN*00*{request.shipment_id}*{ship_date}*{ship_time}"
    
    # Shipment level
    hl1 = "HL*1**S"
    td1 = f"TD1*PLT{len(request.pallets)}*{sum(i.quantity_shipped for i in request.items)}****G*{sum(i.quantity_shipped for i in request.items)}*LB"
    td5 = f"TD5**2*{request.carrier_code or 'CNW'}*M"
    ref = f"REF*BM*{request.bol_number or 'C12824'}"
    dtm_ship = f"DTM*011*{ship_date}"
    if request.estimated_arrival:
        est_date = request.estimated_arrival.strftime("%Y%m%d")
        dtm_est = f"DTM*017*{est_date}"
    
    # Order level
    hl2 = f"HL*2*1*O"
    prf = f"PRF*{order.po_number}"
    
    segments = [isa, gs, st, bsn, hl1, td1, td5, ref, dtm_ship]
    if request.estimated_arrival:
        segments.append(dtm_est)
    segments.append(hl2)
    segments.append(prf)
    
    # Pallet level (for each pallet)
    pallet_count = 1
    for pallet in request.pallets:
        hl_pallet = f"HL*{2 + pallet_count}*{1 + pallet_count}*P"
        man = f"MAN*GM*{pallet.sscc}"
        segments.append(hl_pallet)
        segments.append(man)
        
        # Item level under this pallet
        item_count = 1
        for item in request.items:
            hl_item = f"HL*{2 + pallet_count + item_count}*{2 + pallet_count}*I"
            lin = f"LIN**UP*{item.sku}"
            sn1 = f"SN1**{item.quantity_shipped}*{item.uom}"
            segments.extend([hl_item, lin, sn1])
            item_count += 1
        pallet_count += 1
    
    # Trailer
    ctt = f"CTT*{pallet_count}"
    se = f"SE*{len(segments) + 5}*59773"
    ge = "GE*1*7923"
    iea = "IEA*1*000007923"
    
    segments.extend([ctt, se, ge, iea])
    return "\n".join(segments)


def generate_810_edi(order, request, total):
    """Generate X12 810 Invoice EDI content"""
    
    inv_date = request.invoice_date.strftime("%Y%m%d")
    
    # Header
    isa = f"ISA*00*    *00*    *08*SENDER    *ZZ*RECEIVER    *{inv_date}*0801*U*00401*000000001*0*P*"
    gs = f"GS*IN*SENDER*RECEIVER*{inv_date}*0801*1*X*004010"
    st = "ST*810*0001"
    big = f"BIG*{inv_date}*{request.invoice_number}*{order.po_number}"
    
    segments = [isa, gs, st, big]
    
    # Line items
    line_count = 0
    for line in order.line_items:
        line_count += 1
        it1 = f"IT1*{line.line_number}*{line.quantity_ordered}*{line.uom}*{line.unit_price}*PE*UP*{line.upc or '000000000000'}"
        segments.append(it1)
        
        # Add PID for description if available
        if line.description:
            pid = f"PID*F****{line.description[:80]}"
            segments.append(pid)
    
    # Allowances
    for allowance in request.allowances:
        sac = f"SAC*C{allowance.type}***{allowance.amount}******{allowance.reference or ''}"
        segments.append(sac)
    
    # Totals
    tds = f"TDS*{int(total * 100)}"  # Convert to cents
    segments.append(tds)
    
    # Trailer
    ctt = f"CTT*{line_count}"
    se = f"SE*{len(segments) + 2}*0001"
    ge = "GE*1*1"
    iea = "IEA*1*000000001"
    
    segments.extend([ctt, se, ge, iea])
    return "\n".join(segments)


def generate_860_edi(order, request):
    """Generate X12 860 Purchase Order Change Request"""
    
    change_date = request.effective_date.strftime("%Y%m%d")
    
    # ISA and GS headers
    isa = f"ISA*00*    *00*    *08*SENDER    *ZZ*RECEIVER    *{change_date}*1200*U*00401*000000001*0*P*"
    gs = f"GS*PC*SENDER*RECEIVER*{change_date}*1200*1*X*004010"
    st = "ST*860*0001"
    
    # BCH - Beginning Segment for Change
    bch = f"BCH*04*NE*{request.po_number}**{change_date}"
    
    # Change reason in REF
    ref = f"REF*ZZ*{request.change_reason}"
    
    # POC segments for each line change
    poc_segments = []
    for lc in request.line_changes:
        poc = f"POC*{lc.line_number}*{lc.field}*{lc.new_value}*{lc.old_value}"
        poc_segments.append(poc)
    
    # Totals
    ctt = f"CTT*{len(request.line_changes)}"
    se = f"SE*{5 + len(poc_segments)}*0001"
    ge = "GE*1*1"
    iea = "IEA*1*000000001"
    
    # Combine all
    parts = [isa, gs, st, bch, ref] + poc_segments + [ctt, se, ge, iea]
    return "\n".join(parts)


def generate_820_edi(order, request):
    """Generate X12 820 Payment Order/Remittance Advice"""
    
    pay_date = request.payment_date.strftime("%Y%m%d")
    
    # ISA and GS headers
    isa = f"ISA*00*    *00*    *08*SENDER    *ZZ*RECEIVER    *{pay_date}*1400*U*00401*000000001*0*P*"
    gs = f"GS*RA*SENDER*RECEIVER*{pay_date}*1400*1*X*004010"
    st = "ST*820*0001"
    
    # BPR - Financial Information
    amount_cents = int(request.amount * 100)
    bpr = f"BPR*C*{amount_cents}*C*{request.payment_method}*CTX*01*123456789*DA*987654321*{request.payment_method}"
    
    # REF - Reference
    ref_inv = f"REF*IV*{request.invoice_number}"
    ref_po = f"REF*PO*{request.po_number}"
    
    # DTM - Date
    dtm = f"DTM*009*{pay_date}"
    
    # RMR - Remittance Detail
    rmr = f"RMR*IV*{request.invoice_number}**{amount_cents}"
    
    # Totals
    ctt = "CTT*1"
    se = "SE*9*0001"
    ge = "GE*1*1"
    iea = "IEA*1*000000001"
    
    parts = [isa, gs, st, bpr, ref_inv, ref_po, dtm, rmr, ctt, se, ge, iea]
    return "\n".join(parts)