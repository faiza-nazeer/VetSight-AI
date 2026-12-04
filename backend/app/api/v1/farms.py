from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.farm import Farm
from app.schemas.farm import FarmCreate, FarmResponse, FarmUpdate

router = APIRouter(
    prefix="/farms",
    tags=["Farms"]

)


@router.post(
    "/",
    response_model=FarmResponse,
    status_code=status.HTTP_201_CREATED
)
def create_farm(
    farm_data: FarmCreate,
    db: Session = Depends(get_db)
):
    # Check whether email already exists
    existing_farm = db.query(Farm).filter(
        Farm.email == farm_data.email
    ).first()

    if existing_farm:
        raise HTTPException(
            status_code=400,
            detail="A farm with this email already exists"
        )

    # Create new farm
    new_farm = Farm(**farm_data.model_dump())

    db.add(new_farm)
    db.commit()

    db.refresh(new_farm)

    return new_farm
@router.get(
    "/",
    response_model=list[FarmResponse]
)
def get_all_farms(
    db: Session = Depends(get_db)
):
    farms = db.query(Farm).order_by(Farm.id.desc()).all()
    return farms




@router.get("/{farm_id}", response_model=FarmResponse)
def get_farm_by_id(
    farm_id: int,
    db: Session = Depends(get_db)
):
    farm = db.query(Farm).filter(Farm.id == farm_id).first()

    if not farm:
        raise HTTPException(
            status_code=404,
            detail="Farm not found"
        )

    return farm


@router.get("/{farm_id}", response_model=FarmResponse)
def get_farm_by_id(
    farm_id: int,
    db: Session = Depends(get_db)
):
    farm = db.query(Farm).filter(
        Farm.id == farm_id
    ).first()

    if not farm:
        raise HTTPException(
            status_code=404,
            detail="Farm not found"
        )

    return farm


@router.put("/{farm_id}", response_model=FarmResponse)
def update_farm(
    farm_id: int,
    farm_data: FarmUpdate,
    db: Session = Depends(get_db)
):
    farm = db.query(Farm).filter(
        Farm.id == farm_id
    ).first()

    if not farm:
        raise HTTPException(
            status_code=404,
            detail="Farm not found"
        )

    update_data = farm_data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(farm, key, value)

    db.commit()
    db.refresh(farm)

    return farm


@router.delete("/{farm_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_farm(
    farm_id: int,
    db: Session = Depends(get_db)
):
    farm = db.query(Farm).filter(
        Farm.id == farm_id
    ).first()

    if not farm:
        raise HTTPException(
            status_code=404,
            detail="Farm not found"
        )

    db.delete(farm)
    db.commit()

    return None
