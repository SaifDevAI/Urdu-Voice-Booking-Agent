"""Admin-only routes: prediction/call logs, API model client reload, user & role management."""

from fastapi import APIRouter, Depends, Query

from app.auth import require_role
from app.deps import get_call_log_repo, get_prediction_repo, get_user_repo
from app.pipeline.model import model_registry
from app.repositories.call_log_repo import CallLogRepository
from app.repositories.prediction_repo import PredictionRepository
from app.repositories.user_repo import UserRepository
from app.schemas.auth import RoleUpdateRequest, UserListResponse, UserPublic
from app.utils.errors import NotFoundError

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/logs")
async def get_admin_logs(
    limit: int = Query(default=25, ge=1, le=100),
    skip: int = Query(default=0, ge=0),
    _admin: dict = Depends(require_role("admin")),
    prediction_repo: PredictionRepository = Depends(get_prediction_repo),
    call_log_repo: CallLogRepository = Depends(get_call_log_repo),
) -> dict:
    predictions, pred_total = await prediction_repo.list_logs(limit=limit, skip=skip)
    calls, call_total = await call_log_repo.list_calls(limit=limit, skip=skip)
    return {
        "predictions": {"items": predictions, "total": pred_total},
        "calls": {"items": calls, "total": call_total},
    }


@router.post("/reload-model")
async def reload_model_clients(
    _admin: dict = Depends(require_role("admin")),
) -> dict:
    return model_registry.reload()


@router.get("/users", response_model=UserListResponse)
async def list_users(
    limit: int = Query(default=20, ge=1, le=100),
    skip: int = Query(default=0, ge=0),
    _admin: dict = Depends(require_role("admin")),
    user_repo: UserRepository = Depends(get_user_repo),
) -> dict:
    items, total = await user_repo.list_users(limit=limit, skip=skip)
    return {"items": items, "total": total, "limit": limit, "skip": skip}


@router.put("/users/{user_id}/role", response_model=UserPublic)
async def update_user_role(
    user_id: str,
    payload: RoleUpdateRequest,
    _admin: dict = Depends(require_role("admin")),
    user_repo: UserRepository = Depends(get_user_repo),
) -> dict:
    updated = await user_repo.update_role(user_id, payload.role)
    if not updated:
        raise NotFoundError("User not found")
    return updated
