import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from models.order import OrderStatusEnum


class OrderItemCreate(BaseModel):
    product_id: uuid.UUID
    quantity: int = Field(gt=0, le=50)


class OrderCreateRequest(BaseModel):
    items: list[OrderItemCreate] = Field(min_length=1)
    shipping_address: str = Field(min_length=10, max_length=500)


class OrderStatusUpdateRequest(BaseModel):
    status: OrderStatusEnum


class OrderItemResponse(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    seller_id: uuid.UUID
    product_name: str
    unit_price: Decimal
    quantity: int
    subtotal: Decimal

    model_config = ConfigDict(from_attributes=True)


class OrderResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    status: OrderStatusEnum
    total_amount: Decimal
    shipping_address: str
    items: list[OrderItemResponse]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)