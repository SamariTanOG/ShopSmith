from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from config import settings
from db.session import get_db
from schemas.auth import LoginRequest, SignUpRequest, TokenResponse, UserResponse
from services import auth_service
from shared.auth import COOKIE_NAME, TokenPayload, get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: SignUpRequest, db: Session = Depends(get_db)) -> UserResponse:
    user = auth_service.register_user(db, payload)
    return UserResponse.model_validate(user)


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
def login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    access_token = auth_service.authenticate_user(db, payload)

    # Set HttpOnly cookie for browser session tracking
    response.set_cookie(
        key=COOKIE_NAME,
        value=access_token,
        httponly=True,                              # Prevents JavaScript (XSS) access
        secure=False,                               # Set True in production (HTTPS)
        samesite="lax",                             # Protects against CSRF while allowing normal navigation
        max_age=settings.JWT_EXPIRE_MINUTES * 60,   # Matches JWT expiration in seconds
        path="/",                                   # Sent to all paths/services on localhost
    )

    return TokenResponse(access_token=access_token)


@router.post("/logout", status_code=status.HTTP_200_OK)
def logout(response: Response) -> dict[str, str]:
    response.delete_cookie(key=COOKIE_NAME, path="/")
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=TokenPayload)
def get_me(current_user: TokenPayload = Depends(get_current_user)) -> TokenPayload:
    """Quick endpoint to verify both Cookie and Bearer auth work."""
    return current_user