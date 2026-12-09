from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException

from app.core.auth import (
    CurrentUser,
    get_current_user,
    get_owned_farm_or_404,
    my_farm_ids,
    to_object_id,
)
from app.db.mongo import get_db
from app.schemas.cattle import CattleCreate, CattleResponse, CattleUpdate

router = APIRouter(
    prefix="/cattle",
    tags=["Cattle"]
)


def format_cattle(cattle: dict) -> dict:
    return {
        "id": str(cattle["_id"]),
        "farm_id": str(cattle["farmId"]),
        "tag_number": cattle["tag_number"],
        "animal_type": cattle.get("animal_type", "Cattle"),
        "breed": cattle.get("breed"),
        "gender": cattle["gender"],
        "age_months": cattle.get("age_months"),
        "created_at": cattle.get("createdAt"),
    }


def get_owned_cattle_or_404(db, cattle_id, user: CurrentUser) -> dict:
    """Cattle that belongs to one of the user's farms, else 404."""
    cattle = db.cattle.find_one({
        "_id": to_object_id(cattle_id, "Cattle not found"),
        "farmId": {"$in": my_farm_ids(db, user)}
    })

    if not cattle:
        raise HTTPException(status_code=404, detail="Cattle not found")

    return cattle


# Register new cattle
@router.post("/", response_model=CattleResponse, status_code=201)
def create_cattle(
    cattle_data: CattleCreate,
    db=Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    # Farm must belong to the logged-in user
    farm = get_owned_farm_or_404(db, cattle_data.farm_id, user)

    existing = db.cattle.find_one({
        "tag_number": cattle_data.tag_number,
        "farmId": farm["_id"]
    })

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Tag number already exists in this farm"
        )

    document = cattle_data.model_dump()
    document.pop("farm_id")
    document["farmId"] = farm["_id"]
    document["createdAt"] = datetime.now(timezone.utc)

    result = db.cattle.insert_one(document)

    return format_cattle(db.cattle.find_one({"_id": result.inserted_id}))


# Get all cattle (only of the user's farms)
@router.get("/", response_model=list[CattleResponse])
def get_all_cattle(
    db=Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    cattle = db.cattle.find(
        {"farmId": {"$in": my_farm_ids(db, user)}}
    ).sort("_id", -1)

    return [format_cattle(c) for c in cattle]


# Get cattle by ID
@router.get("/{cattle_id}", response_model=CattleResponse)
def get_cattle(
    cattle_id: str,
    db=Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    return format_cattle(get_owned_cattle_or_404(db, cattle_id, user))


# Update cattle
@router.put("/{cattle_id}", response_model=CattleResponse)
def update_cattle(
    cattle_id: str,
    cattle_data: CattleUpdate,
    db=Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    cattle = get_owned_cattle_or_404(db, cattle_id, user)

    update_data = cattle_data.model_dump(exclude_unset=True)

    if update_data:
        db.cattle.update_one({"_id": cattle["_id"]}, {"$set": update_data})

    return format_cattle(db.cattle.find_one({"_id": cattle["_id"]}))


# Delete cattle
@router.delete("/{cattle_id}")
def delete_cattle(
    cattle_id: str,
    db=Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    cattle = get_owned_cattle_or_404(db, cattle_id, user)

    image_ids = [
        i["_id"] for i in db.cattle_images.find(
            {"cattleId": cattle["_id"]}, {"_id": 1}
        )
    ]

    db.disease_predictions.delete_many({"imageId": {"$in": image_ids}})
    db.cattle_images.delete_many({"cattleId": cattle["_id"]})
    db.cattle.delete_one({"_id": cattle["_id"]})

    return {"message": "Cattle deleted successfully"}
