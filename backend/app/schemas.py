from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional


class OrderResponse(BaseModel):
    order_number: str
    product_name: str
    quantity: int
    total_amount: float
    status: str
    tracking_number: Optional[str]

    class Config:
        from_attributes = True


class TicketCreate(BaseModel):
    customer_email: EmailStr
    order_number: Optional[str] = None
    subject: str
    description: str
    priority: str = "normal"


class TicketResponse(BaseModel):
    ticket_number: str
    customer_id: int
    order_number: Optional[str]
    subject: str
    description: str
    status: str
    priority: str
    created_at: datetime

    class Config:
        from_attributes = True
