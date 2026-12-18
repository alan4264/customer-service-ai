from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import uuid4

from app.database import get_db
from app.models import Customer, Ticket, Order
from app.schemas import TicketCreate

router = APIRouter(
    prefix="/api/tickets",
    tags=["Tickets"]
)


@router.post("/", status_code=201)
def create_ticket(
    request: TicketCreate,
    db: Session = Depends(get_db)
):

    # Find customer
    customer = db.query(Customer).filter(
        Customer.email == request.customer_email
    ).first()

    if not customer:
        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )

    # Validate associated order, if provided
    if request.order_number:
        order = db.query(Order).filter(
            Order.order_number == request.order_number,
            Order.customer_id == customer.id
        ).first()

        if not order:
            raise HTTPException(
                status_code=404,
                detail="Order not found for this customer"
            )

    ticket = Ticket(
        ticket_number=f"TKT-{uuid4().hex[:8].upper()}",
        customer_id=customer.id,
        order_number=request.order_number,
        subject=request.subject,
        description=request.description,
        priority=request.priority,
        status="open"
    )

    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    return {
        "message": "Ticket created successfully",
        "ticket_number": ticket.ticket_number,
        "status": ticket.status
    }


@router.get("/{ticket_number}")
def get_ticket(
    ticket_number: str,
    db: Session = Depends(get_db)
):

    ticket = db.query(Ticket).filter(
        Ticket.ticket_number == ticket_number
    ).first()

    if not ticket:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found"
        )

    return {
        "ticket_number": ticket.ticket_number,
        "customer_email": ticket.customer.email,
        "order_number": ticket.order_number,
        "subject": ticket.subject,
        "description": ticket.description,
        "status": ticket.status,
        "priority": ticket.priority
    }
