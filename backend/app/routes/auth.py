"""Authentication routes: POST /register, POST /token (OAuth2), and GET /me."""

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.auth import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.deps import get_user_repo
from app.repositories.user_repo import UserRepository
from app.schemas.auth import RegisterRequest, TokenResponse, UserPublic
from app.utils.errors import ConflictError, UnauthorizedError

router = APIRouter(tags=["auth"])


@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def register_user(
    payload: RegisterRequest,
    user_repo: UserRepository = Depends(get_user_repo),
) -> dict:
    existing = await user_repo.find_by_email(payload.email)
    if existing:
        raise ConflictError("An account with this email already exists")

    hashed = hash_password(payload.password)
    return await user_repo.create(
        name=payload.name,
        email=payload.email,
        hashed_password=hashed,
        role="user",
    )


@router.post("/token", response_model=TokenResponse)
async def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    user_repo: UserRepository = Depends(get_user_repo),
) -> dict:
    user_doc = await user_repo.find_by_email(form_data.username)
    if not user_doc or not verify_password(form_data.password, user_doc["hashed_password"]):
        raise UnauthorizedError("Incorrect email or password")

    user_id = str(user_doc["_id"])
    role = user_doc.get("role", "user")
    token = create_access_token(user_id=user_id, role=role)

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user_id,
            "name": user_doc["name"],
            "email": user_doc["email"],
            "role": role,
            "created_at": user_doc.get("created_at"),
        },
    }


@router.get("/me", response_model=UserPublic)
async def read_current_user(current_user: dict = Depends(get_current_user)) -> dict:
    return {
        "id": current_user["id"],
        "name": current_user["name"],
        "email": current_user["email"],
        "role": current_user["role"],
    }
