import json
import logging
import time

import numpy as np

from app.core import config
from app.services import classical_service as classical
from app.services import quantum_service as quantum

logger = logging.getLogger("uvicorn.error")

_MANIFEST_CACHE = {}

def get_label_map(n_qubits):
    id_to_label = classical.load_label_map()
    if id_to_label is None or not classical.feature_extractor_path(n_qubits).exists():
        return None
    return id_to_label

def load_manifest():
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
        classical.load_label_map() is not None
        and classical.feature_extractor_path(n_qubits).exists()
        and quantum.quantum_path(n_qubits).exists()
    )
    if not files_exist:
        return False
    if config.USE_BACKEND_BUNDLE:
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
    start = time.perf_counter()
    load_manifest()
    try:
        classical.get_baseline_model()
    except Exception:
        logger.exception("Warm-up: could not load the classical baseline")
    loaded = []
    for n in config.QUBIT_SIZES:
        if not is_ready(n):
            continue
        try:
            t = time.perf_counter()
            classical.get_cnn_model(n)
            quantum.warm_up_circuit(n)
            loaded.append(f"{n}q ({time.perf_counter() - t:.2f}s)")
        except Exception:
            logger.exception("Warm-up: could not load the %s-qubit model", n)
    logger.info("Models warmed up in %.2fs: %s", time.perf_counter() - start, ", ".join(loaded) or "none")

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

    cnn = classical.get_cnn_model(n_qubits)
    if cnn is None:
        raise ValueError(
            f"No trained feature extractor for {n_qubits} qubits. Run notebooks/01_machine_learning/05_train_cnn.ipynb first."
        )
    quantum_model = quantum.get_quantum_model(n_qubits)
    if quantum_model is None:
        raise ValueError(
            f"No trained quantum model for {n_qubits} qubits. "
            "Run notebooks/02_quantum/02_train_hybrid_model.ipynb first."
        )

    image_array, x_tensor = classical.prepare_input(image_data_url)
    cnn_features = classical.extract_features(cnn, x_tensor)
    classical_label, classical_confidence = classical.classical_prediction(x_tensor, cnn, id_to_label)

    probs = quantum.quantum_probabilities(quantum_model, cnn_features)
    n_classes = len(id_to_label)
    pred_id = int(np.argmax(probs))
    ranked = sorted(range(n_classes), key=lambda i: probs[i], reverse=True)[:config.TOP_K]

    return {
        "cleaned_image": classical.prepared_image_to_data_url(image_array),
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
