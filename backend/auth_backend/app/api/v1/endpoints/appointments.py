"""Appointments and prescriptions between farmers and vets."""

from fastapi import APIRouter, Depends

from app.dependencies.auth import get_current_user, require_roles
from app.schemas.appointment import (
    AppointmentIn,
    AppointmentUpdateIn,
    PrescriptionIn,
)
from app.services import appointment_service

router = APIRouter(tags=["Appointments"])


@router.get("/appointments")
def list_appointments(user: dict = Depends(get_current_user)):
    return appointment_service.list_appointments(user)


@router.post("/appointments", status_code=201)
def book_appointment(
    data: AppointmentIn,
    user: dict = Depends(require_roles("farmer")),
):
    return appointment_service.create_appointment(user, data)


@router.patch("/appointments/{appointment_id}")
def update_appointment(
    appointment_id: str,
    data: AppointmentUpdateIn,
    user: dict = Depends(require_roles("farmer", "vet")),
):
    return appointment_service.update_appointment(user, appointment_id, data)


@router.post("/appointments/{appointment_id}/prescription", status_code=201)
def save_prescription(
    appointment_id: str,
    data: PrescriptionIn,
    user: dict = Depends(require_roles("vet")),
):
    return appointment_service.save_prescription(user, appointment_id, data)


@router.get("/prescriptions")
def list_prescriptions(user: dict = Depends(get_current_user)):
    return appointment_service.list_prescriptions(user)
