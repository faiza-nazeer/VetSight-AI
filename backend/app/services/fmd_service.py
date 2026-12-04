from pathlib import Path

import torch
import torch.nn as nn

from PIL import Image
from torchvision import transforms
from torchvision.models import resnet18


# ==================================
# CONFIGURATION
# ==================================

BASE_DIR = Path(__file__).resolve().parents[2]

CHECKPOINT_PATH = (
    BASE_DIR
    / "models"
    / "foot_and_mouth_disease"
    / "resnet18_fmd_finetuned_best.pth"
)

THRESHOLD = 0.50

DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


# ==================================
# IMAGE PREPROCESSING
# ==================================

transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        IMAGENET_MEAN,
        IMAGENET_STD
    )
])


# ==================================
# FMD MODEL SERVICE
# ==================================

class FMDModelService:

    def __init__(self):

        if not CHECKPOINT_PATH.exists():
            raise FileNotFoundError(
                f"FMD checkpoint not found: {CHECKPOINT_PATH}"
            )

        checkpoint = torch.load(
            CHECKPOINT_PATH,
            map_location=DEVICE,
            weights_only=True
        )

        self.class_mapping = checkpoint["class_mapping"]

        self.fmd_index = self.class_mapping["FMD"]
        self.healthy_index = self.class_mapping["Healthy"]

        self.model = resnet18(weights=None)

        self.model.fc = nn.Linear(
            self.model.fc.in_features,
            len(self.class_mapping)
        )

        self.model.load_state_dict(
            checkpoint["model_state_dict"]
        )

        self.model = self.model.to(DEVICE)
        self.model.eval()

        self.epoch = checkpoint["epoch"]

        self.validation_accuracy = (
            checkpoint["best_val_accuracy"] * 100
        )

        print("FMD MODEL LOADED SUCCESSFULLY")
        print("Device:", DEVICE)
        print("Checkpoint epoch:", self.epoch)
        print(
            "Validation accuracy:",
            self.validation_accuracy
        )


    # ==================================
    # PREDICTION
    # ==================================

    @torch.inference_mode()
    def predict(self, image: Image.Image):

        image = image.convert("RGB")

        tensor = transform(image)
        tensor = tensor.unsqueeze(0).to(DEVICE)

        outputs = self.model(tensor)

        probabilities = torch.softmax(
            outputs,
            dim=1
        )[0]

        fmd_probability = probabilities[
            self.fmd_index
        ].item()

        healthy_probability = probabilities[
            self.healthy_index
        ].item()

        if fmd_probability >= THRESHOLD:

            predicted_class = "FMD"
            confidence = fmd_probability

        else:

            predicted_class = "Healthy"
            confidence = healthy_probability

        return {
            "predicted_disease": predicted_class,

            "confidence": round(
                confidence * 100, 2
            ),

            "fmd_probability": round(
                fmd_probability * 100, 2
            ),

            "healthy_probability": round(
                healthy_probability * 100, 2
            ),

            "threshold": THRESHOLD,

            "model": "ResNet18",

            "checkpoint_epoch": self.epoch
        }


# ==================================
# LOAD MODEL ONCE
# ==================================

fmd_service = FMDModelService()
