from pathlib import Path

import torch
import torch.nn as nn

from torchvision import models, transforms
from PIL import Image


# =====================================================
# CONFIGURATION
# =====================================================

BASE_DIR = Path(__file__).resolve().parents[2]

MODEL_PATH = (
    BASE_DIR
    / "models"
    / "new_cattle_classifier"
    / "cattle_resnet50_best.pth"
)

# Must match training class_to_idx order
CLASS_NAMES = ["Cattle", "Non-Cattle"]

IMAGE_SIZE = 224

DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)


# =====================================================
# IMAGE PREPROCESSING
# =====================================================

transform = transforms.Compose([

    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),

    transforms.ToTensor(),

    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )

])


# =====================================================
# CATTLE CLASSIFICATION SERVICE
# =====================================================

class CattleClassificationService:

    def __init__(self):

        self.device = DEVICE
        self.model = None
        self.checkpoint_epoch = None

        self.load_model()

    # =================================================
    # LOAD MODEL
    # =================================================

    def load_model(self):

        if not MODEL_PATH.exists():

            raise FileNotFoundError(
                f"Model checkpoint not found: {MODEL_PATH}"
            )

        print("\n========== VETSIGHT CATTLE CLASSIFIER ==========")
        print("Model Path:", MODEL_PATH)
        print("Device:", self.device)

        checkpoint = torch.load(
            MODEL_PATH,
            map_location=self.device,
            weights_only=True
        )

        if not isinstance(checkpoint, dict):
            raise ValueError("Unsupported checkpoint format.")

        if "state_dict" in checkpoint:

            state_dict = checkpoint["state_dict"]

        elif "model_state_dict" in checkpoint:

            state_dict = checkpoint["model_state_dict"]

        else:

            state_dict = checkpoint

        self.checkpoint_epoch = checkpoint.get("epoch")

        # Remove DataParallel prefix

        state_dict = {
            key.replace("module.", "", 1): value
            for key, value in state_dict.items()
        }

        # Create ResNet50

        self.model = models.resnet50(weights=None)

        # Detect trained FC architecture

        if "fc.1.weight" in state_dict:

            print("Detected Sequential FC Head")

            output_features = state_dict["fc.1.weight"].shape[0]
            input_features = state_dict["fc.1.weight"].shape[1]

            self.model.fc = nn.Sequential(
                nn.Dropout(p=0.3),
                nn.Linear(input_features, output_features)
            )

        elif "fc.weight" in state_dict:

            print("Detected Linear FC Head")

            output_features = state_dict["fc.weight"].shape[0]
            input_features = state_dict["fc.weight"].shape[1]

            self.model.fc = nn.Linear(
                input_features,
                output_features
            )

        else:

            raise ValueError(
                "Unsupported classification head."
            )

        # Verify number of classes

        if output_features != len(CLASS_NAMES):

            raise ValueError(
                f"Model has {output_features} outputs, "
                f"but {len(CLASS_NAMES)} class names are configured."
            )

        # Load weights

        self.model.load_state_dict(
            state_dict,
            strict=True
        )

        self.model.to(self.device)
        self.model.eval()

        # FIX: new checkpoints store "best_val_f1" (no "best_accuracy" key)
        if "best_accuracy" in checkpoint:
            self.best_accuracy = checkpoint["best_accuracy"] * 100
            self.best_metric_name = "Best Accuracy"
        elif "best_val_f1" in checkpoint:
            self.best_accuracy = checkpoint["best_val_f1"] * 100
            self.best_metric_name = "Best Validation Macro F1"
        else:
            self.best_accuracy = None
            self.best_metric_name = "Best Accuracy"

        print("VetSight Cattle Classifier loaded successfully!")
        print("Classes:", CLASS_NAMES)
        print("Checkpoint Epoch:", self.checkpoint_epoch)
        print(
                    self.best_metric_name + ":",
                    round(self.best_accuracy, 2) if self.best_accuracy is not None else "N/A",
                    "%" if self.best_accuracy is not None else ""
                )
        print("===============================================\n")

    # =================================================
    # PREDICT CATTLE / NON-CATTLE
    # =================================================

    def predict(self, image: Image.Image):

        if self.model is None:

            raise RuntimeError("Classification model is not loaded.")

        image = image.convert("RGB")

        input_tensor = transform(image)

        input_tensor = input_tensor.unsqueeze(0)

        input_tensor = input_tensor.to(self.device)

        with torch.inference_mode():

            outputs = self.model(input_tensor)

            probabilities = torch.softmax(
                outputs,
                dim=1
            )[0]

        predicted_index = int(
            torch.argmax(probabilities).item()
        )

        predicted_class = CLASS_NAMES[predicted_index]

        confidence = float(
            probabilities[predicted_index].item()
        )

        probability_dict = {

            CLASS_NAMES[i]: round(
                float(probabilities[i].item()),
                6
            )

            for i in range(len(CLASS_NAMES))

        }

        return {

            "predicted_class": predicted_class,

            "confidence": round(confidence, 6),

            "probabilities": probability_dict,

            "model": "VetSight ResNet50 Cattle Classifier",

            "checkpoint_epoch": self.checkpoint_epoch,

            

        }


# =====================================================
# SINGLETON INSTANCE
# =====================================================

cattle_classification_service = CattleClassificationService()