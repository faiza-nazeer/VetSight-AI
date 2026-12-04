
from PIL import Image

from app.services.lsd_service import lsd_service

test_image = Image.new(
    "RGB",
    (500, 500),
    color=(150, 120, 100)
)

result = lsd_service.predict(test_image)

print("\n========== LSD SERVICE TEST ==========")

print("Prediction:", result["predicted_disease"])
print("Confidence:", result["confidence"])
print("LSD probability:", result["lsd_probability"])
print("Normal probability:", result["normal_probability"])
print("Model:", result["model"])

print("\n======================================")
