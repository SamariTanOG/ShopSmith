import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.product import Product, SectionEnum
from schemas.product import ProductCreateRequest, ProductUpdateRequest
from shared import BadRequestError, ForbiddenError, NotFoundError, RoleEnum, TokenPayload


def _normalize_tags(tags: list[str]) -> list[str]:
    seen: set[str] = set()
    normalized: list[str] = []
    for tag in tags:
        cleaned = tag.strip().lower()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            normalized.append(cleaned)
    return normalized


def create_product(db: Session, payload: ProductCreateRequest, current_user: TokenPayload) -> Product:
    product = Product(
        seller_id=uuid.UUID(current_user.user_id),
        name=payload.name.strip(),
        brand=payload.brand.strip(),
        description=payload.description,
        section=payload.section,
        category=payload.category.strip().lower(),
        sub_category=payload.sub_category.strip().lower() if payload.sub_category else None,
        tags=_normalize_tags(payload.tags),
        attributes=payload.attributes,
        price=payload.price,
        mrp=payload.mrp,
        stock_quantity=payload.stock_quantity,
        image_url=payload.image_url,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def list_products(
    db: Session,
    section: SectionEnum | None = None,
    category: str | None = None,
    sub_category: str | None = None,
    brand: str | None = None,
    search: str | None = None,
    skip: int = 0,
    limit: int = 20,
) -> list[Product]:
    stmt = select(Product).where(Product.is_active.is_(True))

    if section:
        stmt = stmt.where(Product.section == section)
    if category:
        stmt = stmt.where(Product.category == category.strip().lower())
    if sub_category:
        stmt = stmt.where(Product.sub_category == sub_category.strip().lower())
    if brand:
        stmt = stmt.where(Product.brand.ilike(brand.strip()))
    if search:
        stmt = stmt.where(Product.name.ilike(f"%{search.strip()}%"))

    stmt = stmt.order_by(Product.created_at.desc()).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def get_product_by_id(db: Session, product_id: uuid.UUID) -> Product:
    product = db.get(Product, product_id)
    if not product or not product.is_active:
        raise NotFoundError("Product")
    return product


def _verify_owner_or_admin(product: Product, current_user: TokenPayload) -> None:
    is_owner = str(product.seller_id) == current_user.user_id
    is_admin = current_user.role == RoleEnum.ADMIN
    if not (is_owner or is_admin):
        raise ForbiddenError("You can only modify or delete your own products")


def update_product(
    db: Session,
    product_id: uuid.UUID,
    payload: ProductUpdateRequest,
    current_user: TokenPayload,
) -> Product:
    product = db.get(Product, product_id)
    if not product:
        raise NotFoundError("Product")

    _verify_owner_or_admin(product, current_user)

    update_data = payload.model_dump(exclude_unset=True)

    if "name" in update_data and update_data["name"]:
        update_data["name"] = update_data["name"].strip()
    if "brand" in update_data and update_data["brand"]:
        update_data["brand"] = update_data["brand"].strip()
    if "category" in update_data and update_data["category"]:
        update_data["category"] = update_data["category"].strip().lower()
    if "sub_category" in update_data and update_data["sub_category"]:
        update_data["sub_category"] = update_data["sub_category"].strip().lower()
    if "tags" in update_data and update_data["tags"] is not None:
        update_data["tags"] = _normalize_tags(update_data["tags"])

    # Validate mrp >= price when either value changes
    new_price = update_data.get("price", product.price)
    new_mrp = update_data.get("mrp", product.mrp)
    if new_mrp is not None and new_mrp < new_price:
        raise BadRequestError("MRP must be greater than or equal to selling price")

    for field, value in update_data.items():
        setattr(product, field, value)

    db.commit()
    db.refresh(product)
    return product


def delete_product(db: Session, product_id: uuid.UUID, current_user: TokenPayload) -> None:
    product = db.get(Product, product_id)
    if not product:
        raise NotFoundError("Product")

    _verify_owner_or_admin(product, current_user)

    # Soft-delete so historical orders referencing this product_id remain valid
    product.is_active = False
    db.commit()


def deduct_stock(db: Session, product_id: uuid.UUID, quantity: int) -> Product:
    """Atomically locks the product row and reduces stock during checkout."""
    product = db.scalar(
        select(Product).where(Product.id == product_id, Product.is_active.is_(True)).with_for_update()
    )
    if not product:
        raise NotFoundError("Product")
    if product.stock_quantity < quantity:
        raise BadRequestError(f"Insufficient stock for '{product.name}' (available: {product.stock_quantity})")

    product.stock_quantity -= quantity
    db.commit()
    db.refresh(product)
    return product