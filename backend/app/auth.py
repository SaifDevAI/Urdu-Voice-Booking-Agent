"""JWT authentication, salted bcrypt password hashing, and role checks."""

from datetime import datetime, timedelta, timezone
from typing import Callable, Optional

import bcrypt
from bson import ObjectId
from fastapi import Depends, Header, Request
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import get_settings
from app.database import get_database
from app.utils.errors import ForbiddenError, ServiceUnavailableError, UnauthorizedError

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/token", auto_error=False)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a plain-text password using salted bcrypt."""
    raw = password.encode("utf-8")[:72]
    try:
        return pwd_context.hash(password)
    except ValueError:
        # Fallback for bcrypt>=5.0 where passlib's wrap-bug self-test triggers >72B error.
        return bcrypt.hashpw(raw, bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against a stored bcrypt hash."""
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except ValueError:
        return bcrypt.checkpw(
            plain_password.encode("utf-8")[:72],
            hashed_password.encode("utf-8"),
        )


def _require_jwt_secret() -> str:
    settings = get_settings()
    secret = settings.jwt_secret.strip()
    if not secret or secret.startswith("replace-with"):
        raise ServiceUnavailableError(
            "Authentication secret is not configured. Set JWT_SECRET in .env."
        )
    return secret


def create_access_token(user_id: str, role: str) -> str:
    """Create a short-lived signed JWT containing user_id, role, and exp."""
    settings = get_settings()
    secret = _require_jwt_secret()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {
        "user_id": user_id,
        "role": role,
        "exp": expire,
    }
    return jwt.encode(payload, secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT access token."""
    settings = get_settings()
    secret = _require_jwt_secret()
    try:
        payload = jwt.decode(token, secret, algorithms=[settings.jwt_algorithm])
        if not payload.get("user_id") or not payload.get("role"):
            raise UnauthorizedError("Token payload missing required claims")
        return payload
    except JWTError as exc:
        raise UnauthorizedError("Invalid or expired authentication token") from exc


async def get_current_user(
    request: Request,
    token: Optional[str] = Depends(oauth2_scheme),
    x_service_token: Optional[str] = Header(default=None, alias="X-Service-Token"),
) -> dict:
    """Validate Bearer JWT (or internal voice-gateway service token) and return user context."""
    settings = get_settings()

    if token:
        payload = decode_access_token(token)
        db = get_database()
        user_id = payload["user_id"]
        if not ObjectId.is_valid(user_id):
            raise UnauthorizedError("Invalid user identifier in token")
        user_doc = await db["users"].find_one({"_id": ObjectId(user_id)})
        if not user_doc:
            raise UnauthorizedError("User account no longer exists")
        return {
            "id": str(user_doc["_id"]),
            "name": user_doc["name"],
            "email": user_doc["email"],
            "role": user_doc["role"],
            "is_service": False,
        }

    # Internal voice-gateway calls authenticate with SERVICE_TOKEN from .env.
    if x_service_token:
        configured = settings.service_token.strip()
        if not configured or configured.startswith("replace-with"):
            raise UnauthorizedError("Service token authentication is not configured")
        if x_service_token == configured:
            return {
                "id": "voice-gateway",
                "name": "Voice Gateway Service",
                "email": "gateway@internal.local",
                "role": "service",
                "is_service": True,
            }
        raise UnauthorizedError("Invalid service token")

    raise UnauthorizedError("Authentication credentials were not provided")


def require_role(*allowed_roles: str) -> Callable:
    """Dependency factory enforcing one of the allowed roles (403 on mismatch)."""

    async def _role_checker(current_user: dict = Depends(get_current_user)) -> dict:
        if current_user.get("role") not in allowed_roles:
            raise ForbiddenError(
                f"Access denied. Required role: {', '.join(allowed_roles)}"
            )
        return current_user

    return _role_checker
