from fastapi import (
    APIRouter,
    Request,
    UploadFile,
    File,
    Form,
    HTTPException,
    status,
    Depends
)

from datetime import datetime, timezone
from pathlib import Path
from PIL import Image

import uuid
import io

from app.core.auth import (
    CurrentUser,
    get_current_user,
    get_owned_farm_or_404,
    my_farm_ids,
    to_farm_id,
    to_image_id,
    to_object_id,
)
from app.db.mongo import get_db, next_image_id, next_prediction_id

from app.services.cattle_classification_service import (
    cattle_classification_service
)

from app.services.multidisease_service import (
    multidisease_service
)


router = APIRouter(tags=["Cattle Image Detection"])


# =====================================================
# CONFIGURATION
# =====================================================

BASE_DIR = Path(__file__).resolve().parents[3]

UPLOAD_DIR = BASE_DIR / "uploads" / "cattle"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_TYPES = {"image/jpeg", "image/png"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}

MAX_FILE_SIZE = 5 * 1024 * 1024


def clean_image_path(path) -> str:
    """Always return a web path: uploads/cattle/xxx.jpg (no backslashes)."""
    return str(path or "").replace("\\", "/").lstrip("/")


# =====================================================
# MAIN DETECTION API
# POST /api/v1/detections
# =====================================================

@router.post("/detections", status_code=status.HTTP_201_CREATED)
async def detect_disease(
    farmId: str = Form(...),
    ageYears: float = Form(...),
    gender: str = Form(...),
    weightKg: float = Form(None),
    image: UploadFile = File(...),
    db=Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):
    saved_file_path = None
    inserted = {"cattle": None, "image": None, "prediction": None}

    try:
        # 1. Verify selected farm belongs to the logged-in user
        farm = get_owned_farm_or_404(db, farmId, user)

        # 2. Validate cattle details
        if not 0 <= ageYears <= 30:
            raise HTTPException(
                400, "Age must be between 0 and 30 years"
            )

        gender = gender.strip().capitalize()

        if gender not in ["Male", "Female"]:
            raise HTTPException(
                status_code=400,
                detail="Gender must be Male or Female"
            )

        if weightKg is not None and weightKg <= 0:
            raise HTTPException(
                400, "Weight must be greater than zero"
            )

        # 3. Validate file
        extension = Path(image.filename or "").suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                400, "Only JPG, JPEG and PNG images are allowed"
            )

        if image.content_type not in ALLOWED_TYPES:
            raise HTTPException(
                400, "Invalid image content type"
            )

        # 4. Read and validate image
        content = await image.read()

        if not content:
            raise HTTPException(400, "Uploaded image is empty")

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                400, "Maximum image size is 5 MB"
            )

        try:
            with Image.open(io.BytesIO(content)) as img:
                if img.format not in ["JPEG", "PNG"]:
                    raise HTTPException(400, "Invalid image format")

                if img.width < 100 or img.height < 100:
                    raise HTTPException(
                        400,
                        "Image dimensions must be at least 100x100"
                    )

                img.verify()

            with Image.open(io.BytesIO(content)) as img:
                prediction_image = img.convert("RGB")

        except HTTPException:
            raise

        except Exception:
            raise HTTPException(
                400, "Uploaded file is not a valid image"
            )

        # 5. Cattle classification
        try:
            classification_result = (
                cattle_classification_service.predict(
                    prediction_image
                )
            )

        except Exception as error:
            print("Classification error:", repr(error))
            raise HTTPException(
                500, "Cattle classification failed"
            )

        if classification_result["predicted_class"] != "Cattle":
            raise HTTPException(
                400,
                detail={
                    "message": "Uploaded image is not a cattle image",
                    "reason": "out_of_scope",
                    "classification": classification_result
                }
            )

        # 6. Disease prediction
        try:
            disease_result = multidisease_service.predict(
                prediction_image
            )

        except Exception as error:
            print("Disease prediction error:", repr(error))
            raise HTTPException(
                500, "Disease prediction failed"
            )

        predicted_disease = disease_result["predicted_disease"]
        confidence = float(disease_result["confidence"])

        # 7. Generate identifiers and filename
        unique_tag = (
            f"VS-{str(farm['_id']).zfill(3)}-{uuid.uuid4().hex[:12].upper()}"
        )

        filename = f"{uuid.uuid4().hex}{extension}"

        file_path = UPLOAD_DIR / filename

        relative_path = (
            Path("uploads") / "cattle" / filename
        ).as_posix()

        # 8. Save image
        with open(file_path, "wb") as image_file:
            image_file.write(content)

        saved_file_path = file_path

        now = datetime.now(timezone.utc)

        # 9. Create cattle record
        inserted["cattle"] = db.cattle.insert_one({
            "farmId": farm["_id"],
            "tag_number": unique_tag,
            "animal_type": "Cattle",
            "gender": gender,
            "age_months": round(ageYears * 12),
            "createdAt": now
        }).inserted_id

        # 10. Create cattle image record
        inserted["image"] = db.cattle_images.insert_one({
            "_id": next_image_id(db),  # 1, 2, 3 ... in upload order
            "cattleId": inserted["cattle"],
            "farmId": farm["_id"],
            "image_path": str(relative_path),
            "uploadedAt": now
        }).inserted_id

        # 11. Create disease prediction record
        inserted["prediction"] = db.disease_predictions.insert_one({
            "_id": next_prediction_id(db),  # 1, 2, 3 ... detection id
            "farmId": farm["_id"],
            "cattleId": inserted["cattle"],
            "imageId": inserted["image"],
            "predicted_disease": predicted_disease,
            "confidence": confidence,
            "age_years": ageYears,
            "gender": gender,
            "weight_kg": weightKg,
            "prediction_status": "completed",
            "createdAt": now
        }).inserted_id

        saved_file_path = None

        # 12. Frontend-compatible response
        return {
            "message": "Disease detection completed successfully",

            "_id": str(inserted["prediction"]),
            "detectionId": str(inserted["prediction"]),

            "farmId": str(farm["_id"]),
            "cattleId": str(inserted["cattle"]),
            "imageId": str(inserted["image"]),

            "tagNumber": unique_tag,

            "ageYears": ageYears,
            "gender": gender,
            "weightKg": weightKg,

            "disease": predicted_disease,
            "confidence": confidence,

            "imagePath": clean_image_path(relative_path),

            "createdAt": now,

            "classification": classification_result,
            "disease_prediction": disease_result,

            "status": "completed"
        }

    except HTTPException:
        _rollback(db, inserted, saved_file_path)
        raise

    except Exception as error:
        _rollback(db, inserted, saved_file_path)

        print("Detection API error:", repr(error))

        raise HTTPException(
            500, "Failed to complete disease detection"
        )


def _rollback(db, inserted, saved_file_path):
    """Undo a half-finished detection (MongoDB has no multi-insert rollback here)."""

    if inserted.get("prediction"):
        db.disease_predictions.delete_one({"_id": inserted["prediction"]})

    if inserted.get("image"):
        db.cattle_images.delete_one({"_id": inserted["image"]})

    if inserted.get("cattle"):
        db.cattle.delete_one({"_id": inserted["cattle"]})

    if saved_file_path:
        saved_file_path.unlink(missing_ok=True)


# =====================================================
# GET FARM-WISE HEALTH RECORDS
# GET /api/v1/health-records
# =====================================================

@router.get("/health-records")
def get_health_records(
    request: Request,
    farmId: str = None,
    db=Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):

    # Only records of the logged-in user's farms
    allowed = my_farm_ids(db, user)

    if farmId is not None:
        fid = to_farm_id(farmId)
        allowed = [f for f in allowed if f == fid]

    predictions = list(
        db.disease_predictions.find(
            {"farmId": {"$in": allowed}}
        ).sort("_id", -1)
    )

    image_ids = [p["imageId"] for p in predictions]
    images = {
        i["_id"]: i
        for i in db.cattle_images.find({"_id": {"$in": image_ids}})
    }

    cattle_ids = list({i["cattleId"] for i in images.values()})
    cattle_map = {
        c["_id"]: c
        for c in db.cattle.find({"_id": {"$in": cattle_ids}})
    }

    records = []
    base_url = str(request.base_url).rstrip("/")

    for prediction in predictions:

        image = images.get(prediction["imageId"])

        if not image:
            continue

        cattle = cattle_map.get(image["cattleId"])

        if not cattle:
            continue

        records.append({
            "_id": str(prediction["_id"]),
            "detectionId": str(prediction["_id"]),

            "farmId": str(prediction["farmId"]),
            "cattleId": str(cattle["_id"]),
            "imageId": str(image["_id"]),

            "tagNumber": cattle["tag_number"],

            "ageYears": prediction.get("age_years"),
            "gender": prediction.get("gender"),
            "weightKg": prediction.get("weight_kg"),

            "disease": prediction["predicted_disease"],
            "confidence": prediction["confidence"],

            "imagePath": clean_image_path(image["image_path"]),
            "imageUrl": f"{base_url}/{clean_image_path(image['image_path'])}",

            "createdAt": prediction.get("createdAt")
        })

    return records


# =====================================================
# HELPERS: cattle / image must belong to the user's farms
# =====================================================

def get_owned_cattle_or_404(db, cattle_id, user: CurrentUser):
    cattle = db.cattle.find_one({
        "_id": to_object_id(cattle_id, "Cattle not found"),
        "farmId": {"$in": my_farm_ids(db, user)}
    })

    if not cattle:
        raise HTTPException(404, "Cattle not found")

    return cattle


def get_owned_image_or_404(db, image_id, user: CurrentUser):
    image_record = db.cattle_images.find_one({
        "_id": to_image_id(image_id)
    })

    if not image_record:
        raise HTTPException(404, "Cattle image not found")

    cattle = db.cattle.find_one({
        "_id": image_record["cattleId"],
        "farmId": {"$in": my_farm_ids(db, user)}
    })

    if not cattle:
        raise HTTPException(404, "Cattle image not found")

    return image_record, cattle


# =====================================================
# GET ALL IMAGES OF A CATTLE
# GET /api/v1/uploads/cattle-images/{cattle_id}
# =====================================================

@router.get("/uploads/cattle-images/{cattle_id}")
def get_cattle_images(
    cattle_id: str,
    db=Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):

    cattle = get_owned_cattle_or_404(db, cattle_id, user)

    images = list(
        db.cattle_images.find(
            {"cattleId": cattle["_id"]}
        ).sort("_id", -1)
    )

    return {
        "cattleId": str(cattle["_id"]),
        "farmId": str(cattle["farmId"]),
        "totalImages": len(images),

        "images": [
            {
                "imageId": str(img["_id"]),
                "cattleId": str(img["cattleId"]),
                "imagePath": clean_image_path(img["image_path"]),
                "uploadedAt": img.get("uploadedAt")
            }
            for img in images
        ]
    }


# =====================================================
# GET SINGLE IMAGE
# GET /api/v1/uploads/cattle-image/{image_id}
# =====================================================

@router.get("/uploads/cattle-image/{image_id}")
def get_cattle_image(
    image_id: str,
    db=Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):

    image_record, cattle = get_owned_image_or_404(db, image_id, user)

    return {
        "imageId": str(image_record["_id"]),
        "farmId": str(cattle["farmId"]),
        "cattleId": str(image_record["cattleId"]),
        "imagePath": clean_image_path(image_record["image_path"]),
        "uploadedAt": image_record.get("uploadedAt")
    }


# =====================================================
# DELETE IMAGE AND ASSOCIATED PREDICTION
# DELETE /api/v1/uploads/cattle-image/{image_id}
# =====================================================

@router.delete("/uploads/cattle-image/{image_id}")
def delete_cattle_image(
    image_id: str,
    db=Depends(get_db),
    user: CurrentUser = Depends(get_current_user)
):

    image_record, _ = get_owned_image_or_404(db, image_id, user)

    file_path = BASE_DIR / image_record["image_path"]

    try:

        db.disease_predictions.delete_many(
            {"imageId": image_record["_id"]}
        )

        db.cattle_images.delete_one({"_id": image_record["_id"]})

        file_path.unlink(missing_ok=True)

        return {
            "message": "Image and associated prediction deleted successfully",
            "imageId": str(image_record["_id"])
        }

    except Exception as error:

        print("Image deletion error:", repr(error))

        raise HTTPException(
            500, "Failed to delete image"
        )