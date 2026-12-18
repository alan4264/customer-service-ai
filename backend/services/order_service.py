from app.database import SessionLocal
from app.models import Customer, Order


def lookup_order(order_number: str, customer_email: str):
    db = SessionLocal()

    try:
        order = db.query(Order).join(Order.customer).filter(
            Order.order_number == order_number,
            Customer.email == customer_email
        ).first()

        if not order:
            return {
                "found": False,
                "message": "Order not found."
            }

        return {
            "found": True,
            "order_number": order.order_number,
            "product_name": order.product_name,
            "quantity": order.quantity,
            "total_amount": order.total_amount,
            "status": order.status,
            "tracking_number": order.tracking_number
        }

    finally:
        db.close()
