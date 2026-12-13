import uuid

from fastapi import APIRouter, Depends, status
from fastapi.security import APIKeyCookie, HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from db.session import get_db
from schemas.order import OrderCreateRequest, OrderResponse, OrderStatusUpdateRequest
from services import order_service
from shared import RoleEnum, TokenPayload, UnauthorizedError, require_roles
from shared.auth import COOKIE_NAME

router = APIRouter(prefix="/orders", tags=["Orders"])

_bearer = HTTPBearer(auto_error=False)
_cookie = APIKeyCookie(name=COOKIE_NAME, auto_error=False)


def _extract_raw_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    cookie_token: str | None = Depends(_cookie),
) -> str:
    if credentials and credentials.scheme.lower() == "bearer":
        return credentials.credentials
    if cookie_token:
        return cookie_token
    raise UnauthorizedError("Missing authentication token")


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(
    payload: OrderCreateRequest,
    db: Session = Depends(get_db),
    current_user: TokenPayload = Depends(require_roles(RoleEnum.USER, RoleEnum.ADMIN)),
    raw_token: str = Depends(_extract_raw_token),
) -> OrderResponse:
    order = order_service.place_order(db, payload, current_user, raw_token)
    return OrderResponse.model_validate(order)


@router.get("/me", response_model=list[OrderResponse])
def list_my_orders(
    db: Session = Depends(get_db),
    current_user: TokenPayload = Depends(require_roles(RoleEnum.USER, RoleEnum.ADMIN)),
) -> list[OrderResponse]:
    orders = order_service.get_my_orders(db, current_user)
    return [OrderResponse.model_validate(o) for o in orders]


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: TokenPayload = Depends(require_roles(RoleEnum.USER, RoleEnum.ADMIN)),
) -> OrderResponse:
    order = order_service.get_order_by_id(db, order_id, current_user)
    return OrderResponse.model_validate(order)


@router.patch("/{order_id}/status", response_model=OrderResponse)
def change_order_status(
    order_id: uuid.UUID,
    payload: OrderStatusUpdateRequest,
    db: Session = Depends(get_db),
    _: TokenPayload = Depends(require_roles(RoleEnum.SELLER, RoleEnum.ADMIN)),
) -> OrderResponse:
    order = order_service.update_order_status(db, order_id, payload.status)
    return OrderResponse.model_validate(order)