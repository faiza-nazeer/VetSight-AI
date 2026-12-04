
from pathlib import Path

import torch
import torch.nn as nn

from PIL import Image
from torchvision import transforms
from torchvision.models import resnet50


# =====================================================
# CONFIGURATION
# =====================================================

BASE_DIR = Path(__file__).resolve().parents[2]

CHECKPOINT_PATH = (
    BASE_DIR
    / "models"
    / "best_resnet50.pth"
)

DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)


# =====================================================
# CLASS NAMES
# =====================================================

EXPECTED_CLASSES = [
    "Foot-and-Mouth",
    "Healthy",
    "Lumpy",
    "Mange",
    "Pink Eye",
    "Ringworm"
]


# =====================================================
# IMAGE TRANSFORMATION
# =====================================================

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

transform = transforms.Compose([
    transforms.Resize(256),
    transforms.CenterCrop(224),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=IMAGENET_MEAN,
        std=IMAGENET_STD
    )
])


# =====================================================
# MULTI-DISEASE MODEL SERVICE
# =====================================================

class MultiDiseaseModelService:

    def __init__(self):

        if not CHECKPOINT_PATH.exists():
            raise FileNotFoundError(
                f"Checkpoint not found: {CHECKPOINT_PATH}"
            )

        # Load checkpoint

        checkpoint = torch.load(
            CHECKPOINT_PATH,
            map_location=DEVICE,
            weights_only=True
        )

        self.class_names = checkpoint["classes"]

        if self.class_names != EXPECTED_CLASSES:
            raise ValueError(
                f"Class mismatch: {self.class_names}"
            )

        # Build ResNet50 architecture

        self.model = resnet50(weights=None)

        # Checkpoint has direct fc.weight and fc.bias
        self.model.fc = nn.Linear(
            self.model.fc.in_features,
            len(self.class_names)
        )

        # Load trained weights

        self.model.load_state_dict(
            checkpoint["model_state_dict"],
            strict=True
        )

        self.model = self.model.to(DEVICE)

        self.model.eval()

        # Training information

        self.epoch = checkpoint["epoch"]

        self.best_accuracy = (
            checkpoint["best_accuracy"] * 100
        )

        print("\n====================================")
        print("   VETSIGHT RESNET50 DISEASE MODEL")
        print("====================================")

        print("Model: ResNet50")
        print("Device:", DEVICE)
        print("Classes:", self.class_names)
        print("Epoch:", self.epoch)

        print(
            "Best Accuracy:",
            round(self.best_accuracy, 2),
            "%"
        )

        print("Model loaded successfully!")

        print("====================================\n")

    # =================================================
    # PREDICTION
    # =================================================

    @torch.inference_mode()
    def predict(self, image: Image.Image):

        image = image.convert("RGB")

        tensor = transform(image)

        tensor = tensor.unsqueeze(0).to(DEVICE)

        # Model inference

        outputs = self.model(tensor)

        probabilities = torch.softmax(
            outputs,
            dim=1
        )[0]

        # Highest probability

        predicted_index = probabilities.argmax().item()

        predicted_class = self.class_names[predicted_index]

        confidence = probabilities[predicted_index].item()

        # All class probabilities

        probability_results = {
            f"{name.lower().replace(' ', '_').replace('-', '_')}_probability":
                round(probabilities[index].item() * 100, 2)

            for index, name in enumerate(self.class_names)
        }

        return {

            "predicted_disease": predicted_class,

            "confidence": round(
                confidence * 100, 2
            ),

            **probability_results,

            "model": "ResNet50 Multi-Disease",

            "checkpoint_epoch": self.epoch,

            "best_accuracy": round(
                self.best_accuracy, 2
            ),

            "prediction_status": "completed"

        }


# =====================================================
# INITIALIZE SERVICE
# =====================================================

multidisease_service = MultiDiseaseModelService()
