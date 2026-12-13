import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from db.session import get_db
from models.product import SectionEnum
from schemas.product import (
    ProductCreateRequest,
    ProductResponse,
    ProductUpdateRequest,
    StockDeductRequest,
)
from services import product_service
from shared import RoleEnum, TokenPayload, require_roles

router = APIRouter(prefix="/products", tags=["Products"])


# --- Public / Buyer Read Endpoints ---
@router.get("", response_model=list[ProductResponse])
def browse_products(
    section: SectionEnum | None = Query(default=None),
    category: str | None = Query(default=None),
    sub_category: str | None = Query(default=None),
    brand: str | None = Query(default=None),
    search: str | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[ProductResponse]:
    products = product_service.list_products(
        db,
        section=section,
        category=category,
        sub_category=sub_category,
        brand=brand,
        search=search,
        skip=skip,
        limit=limit,
    )
    return [ProductResponse.model_validate(p) for p in products]


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(product_id: uuid.UUID, db: Session = Depends(get_db)) -> ProductResponse:
    product = product_service.get_product_by_id(db, product_id)
    return ProductResponse.model_validate(product)


# --- Seller & Admin Write Endpoints ---
@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def add_product(
    payload: ProductCreateRequest,
    db: Session = Depends(get_db),
    current_user: TokenPayload = Depends(require_roles(RoleEnum.SELLER, RoleEnum.ADMIN)),
) -> ProductResponse:
    product = product_service.create_product(db, payload, current_user)
    return ProductResponse.model_validate(product)


@router.patch("/{product_id}", response_model=ProductResponse)
def edit_product(
    product_id: uuid.UUID,
    payload: ProductUpdateRequest,
    db: Session = Depends(get_db),
    current_user: TokenPayload = Depends(require_roles(RoleEnum.SELLER, RoleEnum.ADMIN)),
) -> ProductResponse:
    product = product_service.update_product(db, product_id, payload, current_user)
    return ProductResponse.model_validate(product)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_product(
    product_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: TokenPayload = Depends(require_roles(RoleEnum.SELLER, RoleEnum.ADMIN)),
) -> None:
    product_service.delete_product(db, product_id, current_user)


# --- Stock Deduction Endpoint (called by order-service on checkout) ---
@router.post("/{product_id}/deduct-stock", response_model=ProductResponse)
def deduct_product_stock(
    product_id: uuid.UUID,
    payload: StockDeductRequest,
    db: Session = Depends(get_db),
    _: TokenPayload = Depends(require_roles(RoleEnum.USER, RoleEnum.ADMIN)),
) -> ProductResponse:
    product = product_service.deduct_stock(db, product_id, payload.quantity)
    return ProductResponse.model_validate(product)