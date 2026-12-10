"""/users endpoints for the logged-in user's own profile."""

from fastapi import APIRouter, Depends

from app.dependencies.auth import get_current_user, require_roles
from app.schemas.user import AvailabilityIn, UpdateProfileIn
from app.services import user_service

router = APIRouter(prefix="/users", tags=["Users"])


@router.patch("/me")
def update_me(data: UpdateProfileIn, user: dict = Depends(get_current_user)):
    return user_service.update_profile(user, data)


@router.put("/me/availability")
def update_availability(data: AvailabilityIn, user: dict = Depends(require_roles("vet"))):
    return user_service.set_availability(user, data)


@router.get("/vets")
def list_vets(region: str | None = None, user: dict = Depends(get_current_user)):
    """Approved vets (with their future slots) for the farmer's booking screen."""
    return user_service.list_vets(region)
