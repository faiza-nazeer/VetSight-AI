
from pathlib import Path

import torch
import torch.nn as nn

from PIL import Image
from torchvision import transforms
from torchvision.models import resnet18


# ----------------------------------
# Configuration
# ----------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]

CHECKPOINT_PATH = (
    BASE_DIR
    / "models"
    / "lumpy_skin_disease"
    / "resnet18_lsd_best.pth"
)

THRESHOLD = 0.50

DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


# ----------------------------------
# Image preprocessing
# ----------------------------------

transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        IMAGENET_MEAN,
        IMAGENET_STD
    )
])


# ----------------------------------
# Model loading
# ----------------------------------

class LSDModelService:

    def __init__(self):

        if not CHECKPOINT_PATH.exists():
            raise FileNotFoundError(
                f"LSD checkpoint not found: {CHECKPOINT_PATH}"
            )

        checkpoint = torch.load(
            CHECKPOINT_PATH,
            map_location=DEVICE,
            weights_only=True
        )

        self.class_mapping = checkpoint["class_mapping"]

        self.lsd_index = self.class_mapping["Lumpy Skin"]
        self.normal_index = self.class_mapping["Normal Skin"]

        self.model = resnet18(weights=None)

        self.model.fc = nn.Linear(
            512,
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

        print("LSD MODEL LOADED SUCCESSFULLY")
        print("Device:", DEVICE)
        print("Checkpoint epoch:", self.epoch)


    # ----------------------------------
    # Prediction
    # ----------------------------------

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

        lsd_probability = probabilities[
            self.lsd_index
        ].item()

        normal_probability = probabilities[
            self.normal_index
        ].item()

        if lsd_probability >= THRESHOLD:

            predicted_class = "Lumpy Skin"

            confidence = lsd_probability

        else:

            predicted_class = "Normal Skin"

            confidence = normal_probability

        return {
            "predicted_disease": predicted_class,
            "confidence": round(confidence * 100, 2),
            "lsd_probability": round(
                lsd_probability * 100, 2
            ),
            "normal_probability": round(
                normal_probability * 100, 2
            ),
            "threshold": THRESHOLD,
            "model": "ResNet18",
            "checkpoint_epoch": self.epoch
        }


# Load model once when service is initialized
lsd_service = LSDModelService()
