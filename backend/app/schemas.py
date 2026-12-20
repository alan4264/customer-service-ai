from pydantic import BaseModel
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
