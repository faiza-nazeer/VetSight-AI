from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.cattle import Cattle
from app.models.farm import Farm
from app.schemas.cattle import CattleCreate, CattleResponse, CattleUpdate

router = APIRouter(
    prefix="/cattle",
    tags=["Cattle"]
)


# Register new cattle
@router.post("/", response_model=CattleResponse, status_code=201)
def create_cattle(
    cattle_data: CattleCreate,
    db: Session = Depends(get_db)
):
    farm = db.query(Farm).filter(
        Farm.id == cattle_data.farm_id
    ).first()

    if not farm:
        raise HTTPException(
            status_code=404,
            detail="Farm not found"
        )

    existing = db.query(Cattle).filter(
        Cattle.tag_number == cattle_data.tag_number,
        Cattle.farm_id == cattle_data.farm_id
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Tag number already exists in this farm"
        )

    new_cattle = Cattle(**cattle_data.model_dump())

    db.add(new_cattle)
    db.commit()
    db.refresh(new_cattle)

    return new_cattle


# Get all cattle
@router.get("/", response_model=list[CattleResponse])
def get_all_cattle(db: Session = Depends(get_db)):
    return db.query(Cattle).order_by(Cattle.id.desc()).all()


# Get cattle by ID
@router.get("/{cattle_id}", response_model=CattleResponse)
def get_cattle(cattle_id: int, db: Session = Depends(get_db)):
    cattle = db.query(Cattle).filter(
        Cattle.id == cattle_id
    ).first()

    if not cattle:
        raise HTTPException(status_code=404, detail="Cattle not found")

    return cattle


# Update cattle
@router.put("/{cattle_id}", response_model=CattleResponse)
def update_cattle(
    cattle_id: int,
    cattle_data: CattleUpdate,
    db: Session = Depends(get_db)
):
    cattle = db.query(Cattle).filter(
        Cattle.id == cattle_id
    ).first()

    if not cattle:
        raise HTTPException(status_code=404, detail="Cattle not found")

    update_data = cattle_data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(cattle, key, value)

    db.commit()
    db.refresh(cattle)

    return cattle


# Delete cattle
@router.delete("/{cattle_id}")
def delete_cattle(cattle_id: int, db: Session = Depends(get_db)):
    cattle = db.query(Cattle).filter(
        Cattle.id == cattle_id
    ).first()

    if not cattle:
        raise HTTPException(status_code=404, detail="Cattle not found")

    db.delete(cattle)
    db.commit()

    return {"message": "Cattle deleted successfully"}
