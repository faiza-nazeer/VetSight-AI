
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
    / "pink_eye"
    / "resnet18_pink_eye_finetuned_best.pth"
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
# PINK EYE MODEL SERVICE
# ==================================

class PinkEyeModelService:

    def __init__(self):

        if not CHECKPOINT_PATH.exists():
            raise FileNotFoundError(
                f"Pink Eye checkpoint not found: {CHECKPOINT_PATH}"
            )

        checkpoint = torch.load(
            CHECKPOINT_PATH,
            map_location=DEVICE,
            weights_only=True
        )

        self.class_mapping = checkpoint["class_mapping"]

        self.healthy_index = self.class_mapping["Healthy"]
        self.infected_index = self.class_mapping["Infected"]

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

        raw_accuracy = float(checkpoint["best_val_accuracy"])

        self.validation_accuracy = (
            raw_accuracy
            if raw_accuracy > 1
            else raw_accuracy * 100
            )

        print("PINK EYE MODEL LOADED SUCCESSFULLY")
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

        infected_probability = probabilities[
            self.infected_index
        ].item()

        healthy_probability = probabilities[
            self.healthy_index
        ].item()

        if infected_probability >= THRESHOLD:

            predicted_class = "Infected"
            confidence = infected_probability

        else:

            predicted_class = "Healthy"
            confidence = healthy_probability

        return {

            "predicted_disease": predicted_class,

            "confidence": round(
                confidence * 100, 2
            ),

            "infected_probability": round(
                infected_probability * 100, 2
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

pink_eye_service = PinkEyeModelService()
