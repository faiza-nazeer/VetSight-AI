from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.core.auth import (
    CurrentUser,
    get_current_user,
    get_owned_farm_or_404,
    my_farm_ids,
    to_farm_id,
    to_image_id,
    to_int_id,
)
from app.db.mongo import get_db, next_prediction_id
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

def clean_image_path(path) -> str:
    """Always return a web path: uploads/cattle/xxx.jpg (no backslashes)."""
    return str(path or "").replace("\\", "/").lstrip("/")


def format_prediction(
    prediction: dict,
    image: dict = None,
    cattle: dict = None,
    base_url: str = ""
) -> dict:

    image_path = clean_image_path(image.get("image_path")) if image else ""

    return {
        "id": str(prediction["_id"]),
        "farm_id": str(prediction["farmId"]),
        "image_id": str(prediction["imageId"]),
        "predicted_disease": prediction["predicted_disease"],
        "confidence": prediction["confidence"],
        "age_years": prediction.get("age_years"),
        "gender": prediction.get("gender"),
        "weight_kg": prediction.get("weight_kg"),
        "prediction_status": prediction.get("prediction_status", "completed"),
        "cattle_id": str(prediction["cattleId"]) if prediction.get("cattleId") is not None else None,
        "tag_number": cattle.get("tag_number") if cattle else None,
        "image_path": image_path or None,
        "image_url": f"{base_url}/{image_path}" if image_path else None,
        "created_at": prediction.get("createdAt")
    }


def load_extras(db, predictions: list):
    """Load the image and cattle of many predictions with only two queries."""
    images = {
        i["_id"]: i
        for i in db.cattle_images.find(
            {"_id": {"$in": [p["imageId"] for p in predictions]}}
        )
    }

    cattle = {
        c["_id"]: c
        for c in db.cattle.find(
            {"_id": {"$in": [p["cattleId"] for p in predictions if p.get("cattleId") is not None]}}
        )
    }

    return images, cattle


# =====================================================
# CREATE PREDICTION
# =====================================================

@router.post(
    "/",
    response_model=DiseasePredictionResponse,
    status_code=status.HTTP_201_CREATED
)
def create_prediction(
    request: Request,
    prediction_data: DiseasePredictionCreate,
    db=Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):

    image = db.cattle_images.find_one({
        "_id": to_image_id(prediction_data.image_id)
    })

    if not image:
        raise HTTPException(
            status_code=404,
            detail="Cattle image not found"
        )

    cattle = db.cattle.find_one({"_id": image["cattleId"]})

    if not cattle:
        raise HTTPException(
            status_code=404,
            detail="Cattle not found"
        )

    # The image's farm must belong to the logged-in user
    farm = get_owned_farm_or_404(db, cattle["farmId"], user)

    existing = db.disease_predictions.find_one({"imageId": image["_id"]})

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Prediction already exists for this image"
        )

    document = {
        "_id": next_prediction_id(db),
        "farmId": farm["_id"],
        "cattleId": cattle["_id"],
        "imageId": image["_id"],
        "predicted_disease": prediction_data.predicted_disease,
        "confidence": prediction_data.confidence,
        "age_years": prediction_data.age_years,
        "gender": prediction_data.gender or cattle.get("gender"),
        "weight_kg": prediction_data.weight_kg,
        "prediction_status": prediction_data.prediction_status,
        "createdAt": datetime.now(timezone.utc)
    }

    try:
        result = db.disease_predictions.insert_one(document)

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Failed to save disease prediction"
        )

    saved = db.disease_predictions.find_one({"_id": result.inserted_id})

    return format_prediction(
        saved,
        image=image,
        cattle=cattle,
        base_url=str(request.base_url).rstrip("/")
    )


# =====================================================
# GET ALL PREDICTIONS
# =====================================================

@router.get(
    "/",
    response_model=list[DiseasePredictionResponse]
)
def get_all_predictions(
    request: Request,
    farm_id: str = None,
    db=Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):

    # Only predictions of the user's own farms
    allowed = my_farm_ids(db, user)

    query = {"farmId": {"$in": allowed}}

    if farm_id is not None:
        fid = to_farm_id(farm_id)
        query = {"farmId": {"$in": [f for f in allowed if f == fid]}}

    predictions = list(db.disease_predictions.find(query).sort("_id", -1))

    images, cattle = load_extras(db, predictions)
    base_url = str(request.base_url).rstrip("/")

    return [
        format_prediction(
            p,
            image=images.get(p["imageId"]),
            cattle=cattle.get(p.get("cattleId")),
            base_url=base_url
        )
        for p in predictions
    ]


# =====================================================
# GET SINGLE PREDICTION
# =====================================================

@router.get(
    "/{prediction_id}",
    response_model=DiseasePredictionResponse
)
def get_prediction(
    request: Request,
    prediction_id: str,
    db=Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):

    prediction = db.disease_predictions.find_one({
        "_id": to_int_id(prediction_id, "Prediction not found"),
        "farmId": {"$in": my_farm_ids(db, user)}
    })

    if not prediction:
        raise HTTPException(
            status_code=404,
            detail="Prediction not found"
        )

    images, cattle = load_extras(db, [prediction])

    return format_prediction(
        prediction,
        image=images.get(prediction["imageId"]),
        cattle=cattle.get(prediction.get("cattleId")),
        base_url=str(request.base_url).rstrip("/")
    )