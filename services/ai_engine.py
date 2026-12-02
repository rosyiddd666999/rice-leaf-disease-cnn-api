import io
import os
import threading
import urllib.request

import numpy as np
import onnxruntime as ort
from PIL import Image

from config import get_settings

CLASS_NAMES = [
    "brown_spot",
    "healthy",
    "leaf_blast",
    "rice_hispa",
    "sheath_blight",
    "tungro",
    "unknown",
]

_session = None
_lock = threading.Lock()


def get_model() -> ort.InferenceSession:
    global _session

    if _session is None:
        with _lock:
            if _session is None:
                settings = get_settings()
                model_path = settings.model_path

                if not os.path.exists(model_path):
                    if not settings.model_url:
                        raise RuntimeError(
                            f"Model '{model_path}' tidak ditemukan dan MODEL_URL tidak diset!"
                        )
                    print(f"Model tidak ditemukan. Mengunduh dari {settings.model_url}...")
                    urllib.request.urlretrieve(settings.model_url, model_path)
                    print("Download selesai!")

                _session = ort.InferenceSession(
                    model_path, providers=["CPUExecutionProvider"]
                )

    return _session


def is_model_loaded() -> bool:
    return _session is not None


def reset_model() -> None:
    global _session
    _session = None


def predict_image(image_bytes: bytes) -> dict:
    session = get_model()
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB").resize((224, 224))
    img_array = np.array(image) / 255.0
    img_array = np.expand_dims(img_array, axis=0).astype(np.float32)

    input_name = session.get_inputs()[0].name
    predictions = session.run(None, {input_name: img_array})[0]
    idx = int(np.argmax(predictions[0]))

    return {
        "predicted_class": CLASS_NAMES[idx],
        "confidence": round(float(np.max(predictions[0])) * 100, 2),
        "all_probabilities": {
            CLASS_NAMES[i]: round(float(predictions[0][i]) * 100, 2)
            for i in range(len(CLASS_NAMES))
        },
    }
