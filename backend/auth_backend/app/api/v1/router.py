"""Collects all /api/v1 routes. Add new module routers here later (farms, animals, ...)."""

from fastapi import APIRouter

from app.api.v1.endpoints import admin, appointments, auth, users

router = APIRouter()


@router.get("/health", tags=["Health"])
def health_check():
    return {"status": "success", "message": "VetSight AI Backend is running"}


router.include_router(auth.router)
router.include_router(users.router)
router.include_router(admin.router)
router.include_router(appointments.router)
