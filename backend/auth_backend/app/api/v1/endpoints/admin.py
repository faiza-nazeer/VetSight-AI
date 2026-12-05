"""/admin endpoints for user approval and management (admin role only)."""

from fastapi import APIRouter, Depends

from app.dependencies.auth import require_roles
from app.schemas.user import UserStatusIn
from app.services import admin_service

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/users")
def list_users(admin: dict = Depends(require_roles("admin"))):
    return admin_service.list_users()


@router.patch("/users/{user_id}/status")
def set_user_status(user_id: str, data: UserStatusIn, admin: dict = Depends(require_roles("admin"))):
    return admin_service.set_user_status(admin, user_id, data.status)


@router.delete("/users/{user_id}")
def delete_user(user_id: str, admin: dict = Depends(require_roles("admin"))):
    return admin_service.delete_user(admin, user_id)
