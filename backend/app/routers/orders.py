from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Order, Customer
from app.schemas import OrderResponse

router = APIRouter(
    prefix="/api/orders",
    tags=["Orders"]
)


@router.get("/{order_number}")
def get_order(order_number: str, db: Session = Depends(get_db)):

    order = db.query(Order).filter(
        Order.order_number == order_number
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return {
        "order_number": order.order_number,
        "customer_name": order.customer.name,
        "customer_email": order.customer.email,
        "product_name": order.product_name,
        "quantity": order.quantity,
        "total_amount": order.total_amount,
        "status": order.status,
        "tracking_number": order.tracking_number
    }


@router.get("/customer/{email}", response_model=list[OrderResponse])
def get_customer_orders(
    email: str,
    db: Session = Depends(get_db)
):

    customer = db.query(Customer).filter(
        Customer.email == email
    ).first()

    if not customer:
        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )

    return customer.orders
