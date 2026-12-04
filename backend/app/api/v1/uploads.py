
from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Form,
    HTTPException,
    status,
    Depends
)

from pathlib import Path
from sqlalchemy.orm import Session
from PIL import Image

import uuid
import io

from app.db.database import get_db

from app.models.farm import Farm
from app.models.cattle import Cattle
from app.models.cattle_image import CattleImage
from app.models.disease_prediction import DiseasePrediction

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


# =====================================================
# MAIN DETECTION API
# POST /api/v1/detections
# =====================================================

@router.post("/detections", status_code=status.HTTP_201_CREATED)

@router.post("/detections", status_code=status.HTTP_201_CREATED)
async def detect_disease(
    farmId: int = Form(...),
    ageYears: float = Form(...),
    gender: str = Form(...),
    weightKg: float = Form(None),
    image: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    saved_file_path = None

    try:
        # 1. Verify selected farm
        farm = db.query(Farm).filter(
            Farm.id == farmId
        ).first()

        if not farm:
            raise HTTPException(404, "Farm not found")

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
            f"VS-{farm.id}-{uuid.uuid4().hex[:12].upper()}"
        )

        filename = f"{uuid.uuid4().hex}{extension}"

        file_path = UPLOAD_DIR / filename

        relative_path = (
            Path("uploads") / "cattle" / filename
        )

        # 8. Save image
        with open(file_path, "wb") as image_file:
            image_file.write(content)

        saved_file_path = file_path

        # 9. Create cattle record
        new_cattle = Cattle(
            farm_id=farm.id,
            tag_number=unique_tag,
            animal_type="Cattle",
            gender=gender,
            age_months=round(ageYears * 12)
        )

        db.add(new_cattle)
        db.flush()

        # 10. Create cattle image record
        image_record = CattleImage(
            cattle_id=new_cattle.id,
            image_path=str(relative_path)
        )

        db.add(image_record)
        db.flush()

        # 11. Create disease prediction record
        prediction_record = DiseasePrediction(
            farm_id=farm.id,
            image_id=image_record.id,
            predicted_disease=predicted_disease,
            confidence=confidence,
            age_years=ageYears,
            gender=gender,
            weight_kg=weightKg,
            prediction_status="completed"
        )

        db.add(prediction_record)

        # 12. Commit all records together
        db.commit()

        db.refresh(new_cattle)
        db.refresh(image_record)
        db.refresh(prediction_record)

        saved_file_path = None

        # 13. Frontend-compatible response
        return {
            "message": "Disease detection completed successfully",

            "_id": str(prediction_record.id),
            "detectionId": prediction_record.id,

            "farmId": farm.id,
            "cattleId": new_cattle.id,
            "imageId": image_record.id,

            "tagNumber": new_cattle.tag_number,

            "ageYears": ageYears,
            "gender": gender,
            "weightKg": weightKg,

            "disease": predicted_disease,
            "confidence": confidence,

            "imagePath": str(relative_path),

            "createdAt": prediction_record.created_at,

            "classification": classification_result,
            "disease_prediction": disease_result,

            "status": "completed"
        }

    except HTTPException:
        db.rollback()

        if saved_file_path:
            saved_file_path.unlink(missing_ok=True)

        raise

    except Exception as error:
        db.rollback()

        if saved_file_path:
            saved_file_path.unlink(missing_ok=True)

        print("Detection API error:", repr(error))

        raise HTTPException(
            500, "Failed to complete disease detection"
        )



# =====================================================
# GET FARM-WISE HEALTH RECORDS
# GET /api/v1/health-records
# =====================================================

@router.get("/health-records")
def get_health_records(
    farmId: int = None,
    db: Session = Depends(get_db)
):

    query = (
        db.query(
            DiseasePrediction,
            Cattle,
            CattleImage
        )
        .join(
            CattleImage,
            DiseasePrediction.image_id == CattleImage.id
        )
        .join(
            Cattle,
            CattleImage.cattle_id == Cattle.id
        )
    )

    if farmId is not None:
        query = query.filter(
            DiseasePrediction.farm_id == farmId
        )

    results = query.order_by(
        DiseasePrediction.id.desc()
    ).all()

    records = []

    for prediction, cattle, image in results:

        records.append({
            "_id": str(prediction.id),
            "detectionId": prediction.id,

            "farmId": prediction.farm_id,
            "cattleId": cattle.id,
            "imageId": image.id,

            "tagNumber": cattle.tag_number,

            "ageYears": prediction.age_years,
            "gender": prediction.gender,
            "weightKg": prediction.weight_kg,

            "disease": prediction.predicted_disease,
            "confidence": prediction.confidence,

            "imagePath": image.image_path,

            "createdAt": prediction.created_at
        })

    return records


# =====================================================
# GET ALL IMAGES OF A CATTLE
# GET /api/v1/uploads/cattle-images/{cattle_id}
# =====================================================

@router.get("/uploads/cattle-images/{cattle_id}")
def get_cattle_images(
    cattle_id: int,
    db: Session = Depends(get_db)
):

    cattle = db.query(Cattle).filter(
        Cattle.id == cattle_id
    ).first()

    if not cattle:
        raise HTTPException(404, "Cattle not found")

    images = db.query(CattleImage).filter(
        CattleImage.cattle_id == cattle_id
    ).order_by(
        CattleImage.id.desc()
    ).all()

    return {
        "cattleId": cattle_id,
        "farmId": cattle.farm_id,
        "totalImages": len(images),

        "images": [
            {
                "imageId": img.id,
                "cattleId": img.cattle_id,
                "imagePath": img.image_path,
                "uploadedAt": img.uploaded_at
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
    image_id: int,
    db: Session = Depends(get_db)
):

    image_record = db.query(CattleImage).filter(
        CattleImage.id == image_id
    ).first()

    if not image_record:
        raise HTTPException(404, "Cattle image not found")

    cattle = db.query(Cattle).filter(
        Cattle.id == image_record.cattle_id
    ).first()

    return {
        "imageId": image_record.id,
        "farmId": cattle.farm_id,
        "cattleId": image_record.cattle_id,
        "imagePath": image_record.image_path,
        "uploadedAt": image_record.uploaded_at
    }


# =====================================================
# DELETE IMAGE AND ASSOCIATED PREDICTION
# DELETE /api/v1/uploads/cattle-image/{image_id}
# =====================================================

@router.delete("/uploads/cattle-image/{image_id}")
def delete_cattle_image(
    image_id: int,
    db: Session = Depends(get_db)
):

    image_record = db.query(CattleImage).filter(
        CattleImage.id == image_id
    ).first()

    if not image_record:
        raise HTTPException(404, "Cattle image not found")

    file_path = BASE_DIR / image_record.image_path

    try:

        db.query(DiseasePrediction).filter(
            DiseasePrediction.image_id == image_id
        ).delete(synchronize_session=False)

        db.delete(image_record)
        db.commit()

        file_path.unlink(missing_ok=True)

        return {
            "message": "Image and associated prediction deleted successfully",
            "imageId": image_id
        }

    except Exception as error:
        db.rollback()

        print("Image deletion error:", repr(error))

        raise HTTPException(
            500, "Failed to delete image"
        )
