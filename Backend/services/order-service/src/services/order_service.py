import uuid
from decimal import Decimal

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from config import settings
from models.order import Order, OrderItem, OrderStatusEnum
from schemas.order import OrderCreateRequest
from shared import BadRequestError, ForbiddenError, NotFoundError, RoleEnum, TokenPayload


def _merge_duplicate_items(items) -> dict[uuid.UUID, int]:
    """Combines duplicate product_ids in the same cart payload."""
    merged: dict[uuid.UUID, int] = {}
    for item in items:
        merged[item.product_id] = merged.get(item.product_id, 0) + item.quantity
    return merged


def place_order(
    db: Session,
    payload: OrderCreateRequest,
    current_user: TokenPayload,
    auth_token: str,
) -> Order:
    merged_items = _merge_duplicate_items(payload.items)
    headers = {"Authorization": f"Bearer {auth_token}"}

    order_items: list[OrderItem] = []
    total_amount = Decimal("0.00")

    with httpx.Client(base_url=settings.PRODUCT_SERVICE_URL, timeout=10.0) as client:
        # 1. Fetch product snapshots & validate stock availability before deducting
        validated_products: list[tuple[dict, int]] = []
        for product_id, qty in merged_items.items():
            res = client.get(f"/products/{product_id}")
            if res.status_code == 404:
                raise NotFoundError(f"Product {product_id}")
            if res.status_code != 200:
                raise BadRequestError("Unable to verify product details from catalog service")

            product_data = res.json()
            if product_data["stock_quantity"] < qty:
                raise BadRequestError(
                    f"Insufficient stock for '{product_data['name']}' (available: {product_data['stock_quantity']})"
                )
            validated_products.append((product_data, qty))

        # 2. Deduct stock via product-service and build snapshotted OrderItems
        for product_data, qty in validated_products:
            product_id = product_data["id"]
            deduct_res = client.post(
                f"/products/{product_id}/deduct-stock",
                json={"quantity": qty},
                headers=headers,
            )
            if deduct_res.status_code != 200:
                detail = deduct_res.json().get("detail", "Stock deduction failed")
                raise BadRequestError(detail)

            unit_price = Decimal(str(product_data["price"]))
            subtotal = unit_price * qty
            total_amount += subtotal

            order_items.append(
                OrderItem(
                    product_id=uuid.UUID(product_id),
                    seller_id=uuid.UUID(product_data["seller_id"]),
                    product_name=product_data["name"],
                    unit_price=unit_price,
                    quantity=qty,
                    subtotal=subtotal,
                )
            )

    # 3. Persist Order + OrderItems atomically in order_db
    order = Order(
        user_id=uuid.UUID(current_user.user_id),
        status=OrderStatusEnum.CONFIRMED,
        total_amount=total_amount,
        shipping_address=payload.shipping_address.strip(),
        items=order_items,
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def get_my_orders(db: Session, current_user: TokenPayload) -> list[Order]:
    stmt = (
        select(Order)
        .where(Order.user_id == uuid.UUID(current_user.user_id))
        .order_by(Order.created_at.desc())
    )
    return list(db.scalars(stmt).all())


def get_order_by_id(db: Session, order_id: uuid.UUID, current_user: TokenPayload) -> Order:
    order = db.get(Order, order_id)
    if not order:
        raise NotFoundError("Order")

    is_owner = str(order.user_id) == current_user.user_id
    is_admin = current_user.role == RoleEnum.ADMIN
    if not (is_owner or is_admin):
        raise ForbiddenError("You can only view your own orders")

    return order


def update_order_status(db: Session, order_id: uuid.UUID, status: OrderStatusEnum) -> Order:
    order = db.get(Order, order_id)
    if not order:
        raise NotFoundError("Order")

    order.status = status
    db.commit()
    db.refresh(order)
    return order