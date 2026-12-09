from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.auth import (
    CurrentUser,
    farm_filter,
    get_current_user,
    get_owned_farm_or_404,
)
from app.db.mongo import get_db, next_farm_id
from app.schemas.farm import FarmCreate, FarmResponse, FarmUpdate

router = APIRouter(
    prefix="/farms",
    tags=["Farms"]
)


def format_farm(farm: dict) -> dict:
    return {
        "id": str(farm["_id"]),
        "farm_name": farm["farm_name"],
        "owner_name": farm["owner_name"],
        "email": farm["email"],
        "phone": farm["phone"],
        "province": farm.get("province"),
        "district": farm["district"],
        "tehsil": farm.get("tehsil"),
        "village": farm.get("village"),
        "address": farm.get("address"),
        "created_at": farm.get("createdAt"),
    }


@router.post(
    "/",
    response_model=FarmResponse,
    status_code=status.HTTP_201_CREATED
)
def create_farm(
    farm_data: FarmCreate,
    db=Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    # One farmer can register as many farms as he wants.
    document = farm_data.model_dump()
    document["_id"] = next_farm_id(db)  # 1, 2, 3 ... in registration order
    document["ownerId"] = user.id
    document["createdAt"] = datetime.now(timezone.utc)

    result = db.farms.insert_one(document)

    return format_farm(db.farms.find_one({"_id": result.inserted_id}))


@router.get(
    "/",
    response_model=list[FarmResponse]
)
def get_all_farms(
    db=Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    # Farmers only get their own farms
    farms = db.farms.find(farm_filter(user)).sort("_id", -1)

    return [format_farm(farm) for farm in farms]


@router.get("/{farm_id}", response_model=FarmResponse)
def get_farm_by_id(
    farm_id: str,
    db=Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    return format_farm(get_owned_farm_or_404(db, farm_id, user))


@router.put("/{farm_id}", response_model=FarmResponse)
def update_farm(
    farm_id: str,
    farm_data: FarmUpdate,
    db=Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    farm = get_owned_farm_or_404(db, farm_id, user)

    update_data = farm_data.model_dump(exclude_unset=True)

    if update_data:
        db.farms.update_one({"_id": farm["_id"]}, {"$set": update_data})

    return format_farm(db.farms.find_one({"_id": farm["_id"]}))


@router.delete("/{farm_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_farm(
    farm_id: str,
    db=Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    farm = get_owned_farm_or_404(db, farm_id, user)

    cattle_ids = [
        c["_id"] for c in db.cattle.find({"farmId": farm["_id"]}, {"_id": 1})
    ]

    # Remove everything that belongs to this farm
    db.disease_predictions.delete_many({"farmId": farm["_id"]})
    db.cattle_images.delete_many({"cattleId": {"$in": cattle_ids}})
    db.cattle.delete_many({"farmId": farm["_id"]})
    db.farms.delete_one({"_id": farm["_id"]})

    return None