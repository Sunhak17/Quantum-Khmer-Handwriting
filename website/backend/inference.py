import base64
import binascii
import io
import json
import logging
import time

import numpy as np
import torch
from pennylane import numpy as pnp
from PIL import Image

import config  # also puts the repo root on sys.path, so `src` imports as a package
from src.cnn_model import CnnFeatureExtractor
from src.preprocess import prepare_image
from src.quantum_model import apply_head, make_qnode

BASELINE_FEATURES = 64

logger = logging.getLogger("uvicorn.error")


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
    """Reject images whose pixel count would make decoding expensive (e.g. a tiny PNG that
    expands to gigabytes). PIL reads only the header here, not the pixels."""
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            width, height = img.size
    except Exception:
        raise ValueError("Could not read the image. Upload a PNG or JPEG.") from None
    if width * height > config.MAX_IMAGE_PIXELS:
        raise ValueError(f"Image is too large ({width}x{height} pixels).")

_LABEL_MAP_CACHE = {}
_CNN_CACHE = {}
_QUANTUM_CACHE = {}
_BASELINE_CACHE = {}
_MANIFEST_CACHE = {}

def _feature_extractor_path(n_qubits):
    return config.QUANTUM_MODELS_DIR / f"{n_qubits}q" / "feature_extractor.pt"

def _quantum_path(n_qubits):
    return config.QUANTUM_MODELS_DIR / f"{n_qubits}q" / "best.npz"

def load_label_map():
    if "map" not in _LABEL_MAP_CACHE:
        if not config.LABEL_MAP_PATH.exists():
            _LABEL_MAP_CACHE["map"] = None
        else:
            with open(config.LABEL_MAP_PATH, encoding="utf-8") as f:
                label_map = json.load(f)
            _LABEL_MAP_CACHE["map"] = {v: k for k, v in label_map.items()}
    return _LABEL_MAP_CACHE["map"]

def get_label_map(n_qubits):
    id_to_label = load_label_map()
    if id_to_label is None or not _feature_extractor_path(n_qubits).exists():
        return None
    return id_to_label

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
            else load_cnn(_feature_extractor_path(n_qubits), n_qubits, len(id_to_label))
        )
    return _CNN_CACHE[n_qubits]

def get_baseline_model():
    if "baseline" not in _BASELINE_CACHE:
        id_to_label = load_label_map()
        model = None if id_to_label is None else load_cnn(config.BASELINE_CNN_PATH, BASELINE_FEATURES, len(id_to_label))
        _BASELINE_CACHE["baseline"] = None if model is None else (model, id_to_label)
    return _BASELINE_CACHE["baseline"]

def get_quantum_model(n_qubits):
    if n_qubits not in _QUANTUM_CACHE:
        path = _quantum_path(n_qubits)
        if not path.exists():
            _QUANTUM_CACHE[n_qubits] = None
        else:
            data = np.load(path)
            weights = pnp.array(data["weights"])
            reupload = bool(data["reupload"]) if "reupload" in data.files else False
            qnode = make_qnode(n_qubits, n_layers=weights.shape[0], reupload=reupload)
            head = (
                np.array(data["head_weight"]),
                np.array(data["head_bias"]),
                float(data["log_scale"]),
            )
            _QUANTUM_CACHE[n_qubits] = (qnode, weights, head)
    return _QUANTUM_CACHE[n_qubits]


def load_manifest():
    """Accuracy numbers written by notebooks/02_quantum/06_export_models.ipynb.
    Only the exported backend bundle has one; returns {} otherwise."""
    if "manifest" not in _MANIFEST_CACHE:
        manifest = {}
        if config.USE_BACKEND_BUNDLE and config.MANIFEST_PATH.exists():
            try:
                manifest = json.loads(config.MANIFEST_PATH.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as e:
                logger.warning("Could not read %s: %s", config.MANIFEST_PATH, e)
        _MANIFEST_CACHE["manifest"] = manifest
    return _MANIFEST_CACHE["manifest"]


def model_info():
    manifest = load_manifest()
    return {
        "exported_at": manifest.get("exported_at"),
        "qubit_counts": manifest.get("qubit_counts", {}),
        "classical_baseline": manifest.get("classical_baseline"),
    }


def is_ready(n_qubits):
    files_exist = (
        load_label_map() is not None
        and _feature_extractor_path(n_qubits).exists()
        and _quantum_path(n_qubits).exists()
    )
    if not files_exist:
        return False
    if config.USE_BACKEND_BUNDLE:
        # The export notebook writes a manifest entry for every model it copies. Model files
        # without one were not exported by it (e.g. copied in by hand) and may be stale.
        return str(n_qubits) in load_manifest().get("qubit_counts", {})
    return True


def available_qubit_options():
    accuracies = load_manifest().get("qubit_counts", {})
    options = []
    for n in config.QUBIT_SIZES:
        id_to_label = get_label_map(n)
        acc = accuracies.get(str(n), {})
        options.append({
            "n_qubits": n,
            "ready": is_ready(n),
            "n_classes": len(id_to_label) if id_to_label else None,
            "val_accuracy": acc.get("val_accuracy"),
            "test_accuracy": acc.get("test_accuracy"),
        })
    return options


def warm_up():
    """Load every ready model and run each circuit once, so the first request doesn't pay
    for loading weights and building the simulator. Failures are logged, not raised:
    the server still starts and the request path reports the error."""
    start = time.perf_counter()
    load_manifest()
    try:
        get_baseline_model()
    except Exception:
        logger.exception("Warm-up: could not load the classical baseline")
    loaded = []
    for n in config.QUBIT_SIZES:
        if not is_ready(n):
            continue
        try:
            t = time.perf_counter()
            get_cnn_model(n)
            qnode, weights, _ = get_quantum_model(n)
            qnode(pnp.zeros(n), weights)
            loaded.append(f"{n}q ({time.perf_counter() - t:.2f}s)")
        except Exception:
            logger.exception("Warm-up: could not load the %s-qubit model", n)
    logger.info("Models warmed up in %.2fs: %s", time.perf_counter() - start, ", ".join(loaded) or "none")

def classical_prediction(x_tensor, cnn, id_to_label):
    baseline = get_baseline_model()
    if baseline is not None:
        cnn, id_to_label = baseline
    with torch.no_grad():
        probs = torch.softmax(cnn(x_tensor), dim=1).numpy()[0]
    pred_id = int(np.argmax(probs))
    return id_to_label[pred_id], float(probs[pred_id])

def predict_drawing(image_data_url, n_qubits):
    if n_qubits not in config.QUBIT_SIZES:
        raise ValueError(f"n_qubits must be one of {config.QUBIT_SIZES}")
    if not is_ready(n_qubits):
        raise ValueError(
            f"The {n_qubits}-qubit model is not available. Train it, then export it with "
            "notebooks/02_quantum/06_export_models.ipynb."
        )

    id_to_label = get_label_map(n_qubits)
    if id_to_label is None:
        raise ValueError(f"No label map for {n_qubits} qubits. Run notebooks/01_machine_learning/05_train_cnn.ipynb first.")

    cnn = get_cnn_model(n_qubits)
    if cnn is None:
        raise ValueError(
            f"No trained feature extractor for {n_qubits} qubits. Run notebooks/01_machine_learning/05_train_cnn.ipynb first."
        )
    quantum_result = get_quantum_model(n_qubits)
    if quantum_result is None:
        raise ValueError(
            f"No trained quantum model for {n_qubits} qubits. "
            "Run notebooks/02_quantum/02_train_hybrid_model.ipynb first."
        )

    raw_bytes = decode_data_url(image_data_url)
    check_image_dimensions(raw_bytes)
    image_array = prepare_image(raw_bytes, img_height=config.IMG_HEIGHT, img_width=config.IMG_WIDTH)

    x_tensor = torch.tensor(image_array, dtype=torch.float32).unsqueeze(0).unsqueeze(0)
    with torch.no_grad():
        cnn_features = cnn.features(x_tensor).numpy()[0]

    classical_label, classical_confidence = classical_prediction(x_tensor, cnn, id_to_label)

    qnode, weights, head = quantum_result
    n_classes = len(id_to_label)
    raw_output = np.array(qnode(pnp.array(cnn_features), weights))
    head_weight, head_bias, log_scale = head
    probs = apply_head(raw_output, head_weight, head_bias, log_scale)
    pred_id = int(np.argmax(probs))

    ranked = sorted(range(n_classes), key=lambda i: probs[i], reverse=True)[:config.TOP_K]

    return {
        "cleaned_image": prepared_image_to_data_url(image_array),
        "cnn_features": cnn_features.tolist(),
        "n_classes": n_classes,
        "prediction": id_to_label[pred_id],
        "confidence": float(probs[pred_id]),
        "top_predictions": [
            {"label": id_to_label[i], "probability": float(probs[i])} for i in ranked
        ],
        "classical_prediction": classical_label,
        "classical_confidence": classical_confidence,
    }

def prepared_image_to_data_url(image_array):
    img = Image.fromarray((image_array * 255).astype(np.uint8), mode="L")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")