import base64
import binascii
import io
import json

import numpy as np
import torch
from PIL import Image

from app.core import config
from src.machine_learning.preprocess import prepare_image
from src.machine_learning.cnn_model import CnnFeatureExtractor

BASELINE_FEATURES = 64

_LABEL_MAP_CACHE = {}
_CNN_CACHE = {}
_BASELINE_CACHE = {}

def decode_data_url(data_url):
    if data_url.startswith("data:"):
        data_url = data_url.split(",", 1)[-1]
    try:
        raw = base64.b64decode(data_url, validate=True)
    except (binascii.Error, ValueError):
        raise ValueError("Image is not valid base64.") from None
    if not raw:
        raise ValueError("Image is empty.")
    if len(raw) > config.MAX_IMAGE_BYTES:
        raise ValueError(f"Image is too large (max {config.format_bytes(config.MAX_IMAGE_BYTES)}).")
    return raw

def check_image_dimensions(raw_bytes):
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            width, height = img.size
    except Exception:
        raise ValueError("Could not read the image. Upload a PNG or JPEG.") from None
    if width * height > config.MAX_IMAGE_PIXELS:
        raise ValueError(f"Image is too large ({width}x{height} pixels).")

def prepare_input(image_data_url):
    raw_bytes = decode_data_url(image_data_url)
    check_image_dimensions(raw_bytes)
    image_array = prepare_image(raw_bytes, img_height=config.IMG_HEIGHT, img_width=config.IMG_WIDTH)
    x_tensor = torch.tensor(image_array, dtype=torch.float32).unsqueeze(0).unsqueeze(0)
    return image_array, x_tensor

def prepared_image_to_data_url(image_array):
    img = Image.fromarray((image_array * 255).astype(np.uint8), mode="L")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

def feature_extractor_path(n_qubits):
    return config.QUANTUM_MODELS_DIR / f"{n_qubits}q" / "feature_extractor.pt"

def load_label_map():
    if "map" not in _LABEL_MAP_CACHE:
        if not config.LABEL_MAP_PATH.exists():
            _LABEL_MAP_CACHE["map"] = None
        else:
            with open(config.LABEL_MAP_PATH, encoding="utf-8") as f:
                label_map = json.load(f)
            _LABEL_MAP_CACHE["map"] = {v: k for k, v in label_map.items()}
    return _LABEL_MAP_CACHE["map"]

def load_cnn(path, n_features, n_classes):
    if not path.exists():
        return None
    model = CnnFeatureExtractor(n_features, n_classes)
    model.load_state_dict(torch.load(path, map_location="cpu"))
    model.eval()
    return model

def get_cnn_model(n_qubits):
    if n_qubits not in _CNN_CACHE:
        id_to_label = load_label_map()
        _CNN_CACHE[n_qubits] = (
            None if id_to_label is None
            else load_cnn(feature_extractor_path(n_qubits), n_qubits, len(id_to_label))
        )
    return _CNN_CACHE[n_qubits]

def get_baseline_model():
    if "baseline" not in _BASELINE_CACHE:
        id_to_label = load_label_map()
        model = None if id_to_label is None else load_cnn(config.BASELINE_CNN_PATH, BASELINE_FEATURES, len(id_to_label))
        _BASELINE_CACHE["baseline"] = None if model is None else (model, id_to_label)
    return _BASELINE_CACHE["baseline"]

def extract_features(cnn, x_tensor):
    with torch.no_grad():
        return cnn.features(x_tensor).numpy()[0]

def classical_prediction(x_tensor, cnn, id_to_label):
    baseline = get_baseline_model()
    if baseline is not None:
        cnn, id_to_label = baseline
    with torch.no_grad():
        probs = torch.softmax(cnn(x_tensor), dim=1).numpy()[0]
    pred_id = int(np.argmax(probs))
    return id_to_label[pred_id], float(probs[pred_id])