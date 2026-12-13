import uuid
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum as SAEnum,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from db.session import Base


class SectionEnum(str, Enum):
    MEN = "MEN"
    WOMEN = "WOMEN"
    KIDS = "KIDS"
    UNISEX = "UNISEX"
    BEAUTY = "BEAUTY"
    HOME = "HOME"
    GROCERY = "GROCERY"  # Fixed indentation inside SectionEnum


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        # Speeds up taxonomy browsing (e.g. MEN -> topwear -> t-shirts)
        Index("ix_products_section_category", "section", "category", "sub_category"),
        CheckConstraint("price > 0", name="ck_products_price_positive"),
        CheckConstraint("mrp IS NULL OR mrp >= price", name="ck_products_mrp_gte_price"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    seller_id: Mapped[uuid.UUID] = mapped_column(index=True, nullable=False)

    name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    brand: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Taxonomy for browsing & recommendations
    section: Mapped[SectionEnum] = mapped_column(
        SAEnum(SectionEnum, name="section_enum"),
        index=True,
        nullable=False,
    )
    category: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    sub_category: Mapped[str | None] = mapped_column(String(100), index=True, nullable=True)

    # Style / genre metadata for content-based & embedding recommendations
    # Example: ["casual", "streetwear", "cotton"]
    tags: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    # Example: {"color": "Black", "fit": "Oversized", "occasion": "Casual"}
    attributes: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    mrp: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    stock_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )