import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from models.product import SectionEnum


class ProductCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    brand: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    section: SectionEnum
    category: str = Field(min_length=2, max_length=100)
    sub_category: str | None = Field(default=None, max_length=100)
    tags: list[str] = Field(default_factory=list)
    attributes: dict[str, Any] = Field(default_factory=dict)
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    mrp: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    stock_quantity: int = Field(ge=0)
    image_url: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_mrp(self) -> "ProductCreateRequest":
        if self.mrp is not None and self.mrp < self.price:
            raise ValueError("MRP must be greater than or equal to selling price")
        return self


class ProductUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    brand: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    section: SectionEnum | None = None
    category: str | None = Field(default=None, min_length=2, max_length=100)
    sub_category: str | None = Field(default=None, max_length=100)
    tags: list[str] | None = None
    attributes: dict[str, Any] | None = None
    price: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    mrp: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    stock_quantity: int | None = Field(default=None, ge=0)
    image_url: str | None = Field(default=None, max_length=500)
    is_active: bool | None = None


class StockDeductRequest(BaseModel):
    quantity: int = Field(gt=0)


class ProductResponse(BaseModel):
    id: uuid.UUID
    seller_id: uuid.UUID
    name: str
    brand: str
    description: str | None
    section: SectionEnum
    category: str
    sub_category: str | None
    tags: list[str]
    attributes: dict[str, Any]
    price: Decimal
    mrp: Decimal | None
    stock_quantity: int
    image_url: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)