import base64
import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

# website/backend is put on sys.path by pytest.ini (pythonpath = .).
import config
import inference
from main import app

client = TestClient(app)


def _png_data_url(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _sample_drawing_data_url():
    img = Image.new("L", (300, 120), color=255)
    draw = ImageDraw.Draw(img)
    draw.line([(60, 30), (60, 90), (240, 90)], fill=0, width=10)
    return _png_data_url(img)


def _first_ready_qubits():
    for option in client.get("/api/qubit-options").json():
        if option["ready"]:
            return option["n_qubits"]
    pytest.skip("no trained model is deployed in website/backend/models")


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_qubit_options():
    response = client.get("/api/qubit-options")
    assert response.status_code == 200
    options = response.json()
    assert {o["n_qubits"] for o in options} == set(config.QUBIT_SIZES)
    for option in options:
        assert "ready" in option
        assert "n_classes" in option
        assert "test_accuracy" in option
        if option["test_accuracy"] is not None:
            assert 0.0 <= option["test_accuracy"] <= 1.0


def test_limits():
    response = client.get("/api/limits")
    assert response.status_code == 200
    assert response.json() == {"max_image_bytes": config.MAX_IMAGE_BYTES}


def test_model_info():
    response = client.get("/api/model-info")
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"exported_at", "qubit_counts", "classical_baseline"}
    for entry in body["qubit_counts"].values():
        assert 0.0 <= entry["test_accuracy"] <= 1.0


# Every model that /api/qubit-options reports as ready must actually predict: a 400 here means
# the deployed bundle is broken, so it fails the test instead of being skipped.
@pytest.mark.parametrize("n_qubits", config.QUBIT_SIZES)
def test_predict_contract(n_qubits):
    if not inference.is_ready(n_qubits):
        pytest.skip(f"{n_qubits}-qubit model is not deployed")

    payload = {"image": _sample_drawing_data_url(), "n_qubits": n_qubits}
    response = client.post("/api/predict", json=payload)
    assert response.status_code == 200, response.text

    body = response.json()
    assert isinstance(body["prediction"], str) and body["prediction"]
    assert 0.0 <= body["confidence"] <= 1.0
    assert len(body["cnn_features"]) == n_qubits
    assert body["n_classes"] > 0
    assert 1 <= len(body["top_predictions"]) <= config.TOP_K
    assert body["top_predictions"][0]["label"] == body["prediction"]
    probs = [entry["probability"] for entry in body["top_predictions"]]
    assert probs == sorted(probs, reverse=True)
    assert isinstance(body["classical_prediction"], str) and body["classical_prediction"]
    assert 0.0 <= body["classical_confidence"] <= 1.0
    assert body["cleaned_image"].startswith("data:image/png;base64,")


def test_ready_models_match_manifest():
    # With the deployed bundle, only models the export notebook recorded may be offered.
    if not config.USE_BACKEND_BUNDLE:
        pytest.skip("not using the backend model bundle")
    exported = {int(n) for n in inference.load_manifest().get("qubit_counts", {})}
    ready = {o["n_qubits"] for o in client.get("/api/qubit-options").json() if o["ready"]}
    assert ready == exported & set(config.QUBIT_SIZES)


def test_predict_rejects_model_that_is_not_ready():
    not_ready = [n for n in config.QUBIT_SIZES if not inference.is_ready(n)]
    if not not_ready:
        pytest.skip("every qubit size is deployed")
    payload = {"image": _sample_drawing_data_url(), "n_qubits": not_ready[0]}
    response = client.post("/api/predict", json=payload)
    assert response.status_code == 400
    assert "not available" in response.json()["detail"]


def test_predict_rejects_bad_qubit_count():
    payload = {"image": _sample_drawing_data_url(), "n_qubits": 3}
    response = client.post("/api/predict", json=payload)
    assert response.status_code == 400


def test_predict_rejects_invalid_base64():
    payload = {"image": "data:image/png;base64,not*valid*base64", "n_qubits": _first_ready_qubits()}
    response = client.post("/api/predict", json=payload)
    assert response.status_code == 400
    assert "base64" in response.json()["detail"]


def test_predict_rejects_non_image():
    payload = {"image": base64.b64encode(b"hello, not an image").decode(), "n_qubits": _first_ready_qubits()}
    response = client.post("/api/predict", json=payload)
    assert response.status_code == 400


def test_predict_rejects_empty_image():
    response = client.post("/api/predict", json={"image": "", "n_qubits": _first_ready_qubits()})
    assert response.status_code == 422


def test_predict_rejects_huge_pixel_count(monkeypatch):
    monkeypatch.setattr(config, "MAX_IMAGE_PIXELS", 100 * 100)
    payload = {"image": _png_data_url(Image.new("L", (200, 200), color=255)), "n_qubits": _first_ready_qubits()}
    response = client.post("/api/predict", json=payload)
    assert response.status_code == 400
    assert "too large" in response.json()["detail"]


def test_rejects_oversized_body():
    big = "A" * (config.MAX_BODY_BYTES + 1)
    response = client.post("/api/predict", json={"image": big, "n_qubits": 6})
    assert response.status_code == 413
    assert "too large" in response.json()["detail"]


def test_rejects_oversized_chunked_body():
    def chunks():
        chunk = b"A" * (1024 * 1024)
        for _ in range(config.MAX_BODY_BYTES // len(chunk) + 2):
            yield chunk

    response = client.post("/api/predict", content=chunks(), headers={"Content-Type": "application/json"})
    assert response.status_code == 413


def test_warm_up_loads_ready_models():
    inference.warm_up()
    for n in config.QUBIT_SIZES:
        if inference.is_ready(n):
            assert inference._CNN_CACHE.get(n) is not None
            assert inference._QUANTUM_CACHE.get(n) is not None
