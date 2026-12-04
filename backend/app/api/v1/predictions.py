from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db

from app.models.cattle import Cattle
from app.models.cattle_image import CattleImage
from app.models.disease_prediction import DiseasePrediction

from app.schemas.disease_prediction import (
    DiseasePredictionCreate,
    DiseasePredictionResponse
)


router = APIRouter(
    prefix="/predictions",
    tags=["Disease Predictions"]
)


# =====================================================
# FORMAT RESPONSE
# =====================================================

def format_prediction(prediction):

    return {
        "id": prediction.id,
        "farm_id": prediction.farm_id,
        "image_id": prediction.image_id,
        "predicted_disease": prediction.predicted_disease,
        "confidence": prediction.confidence,
        "age_years": prediction.age_years,
        "gender": prediction.gender,
        "weight_kg": prediction.weight_kg,
        "prediction_status": prediction.prediction_status,
        "created_at": prediction.created_at
    }


# =====================================================
# CREATE PREDICTION
# =====================================================

@router.post(
    "/",
    response_model=DiseasePredictionResponse,
    status_code=status.HTTP_201_CREATED
)
def create_prediction(
    prediction_data: DiseasePredictionCreate,
    db: Session = Depends(get_db)
):

    image = db.query(CattleImage).filter(
        CattleImage.id == prediction_data.image_id
    ).first()

    if not image:
        raise HTTPException(
            status_code=404,
            detail="Cattle image not found"
        )

    cattle = db.query(Cattle).filter(
        Cattle.id == image.cattle_id
    ).first()

    if not cattle:
        raise HTTPException(
            status_code=404,
            detail="Cattle not found"
        )

    existing = db.query(DiseasePrediction).filter(
        DiseasePrediction.image_id == image.id
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Prediction already exists for this image"
        )

    new_prediction = DiseasePrediction(
        farm_id=cattle.farm_id,
        image_id=image.id,
        predicted_disease=prediction_data.predicted_disease,
        confidence=prediction_data.confidence,
        age_years=prediction_data.age_years,
        gender=prediction_data.gender or cattle.gender,
        weight_kg=prediction_data.weight_kg,
        prediction_status=prediction_data.prediction_status
    )

    try:
        db.add(new_prediction)
        db.commit()
        db.refresh(new_prediction)

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Failed to save disease prediction"
        )

    return format_prediction(new_prediction)


# =====================================================
# GET ALL PREDICTIONS
# =====================================================

@router.get(
    "/",
    response_model=list[DiseasePredictionResponse]
)
def get_all_predictions(
    farm_id: int = None,
    db: Session = Depends(get_db)
):

    query = db.query(DiseasePrediction)

    if farm_id is not None:
        query = query.filter(
            DiseasePrediction.farm_id == farm_id
        )

    predictions = query.order_by(
        DiseasePrediction.id.desc()
    ).all()

    return [
        format_prediction(prediction)
        for prediction in predictions
    ]


# =====================================================
# GET SINGLE PREDICTION
# =====================================================

@router.get(
    "/{prediction_id}",
    response_model=DiseasePredictionResponse
)
def get_prediction(
    prediction_id: int,
    db: Session = Depends(get_db)
):

    prediction = db.query(DiseasePrediction).filter(
        DiseasePrediction.id == prediction_id
    ).first()

    if not prediction:
        raise HTTPException(
            status_code=404,
            detail="Prediction not found"
        )

    return format_prediction(prediction)