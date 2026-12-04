from typing import Optional

from pydantic import BaseModel, Field

import config


class PredictRequest(BaseModel):
    image: str = Field(min_length=1, max_length=config.MAX_IMAGE_BASE64_CHARS)
    # Checked against the deployed qubit sizes in inference.predict_drawing (returns 400).
    n_qubits: int


class TopPrediction(BaseModel):
    label: str
    probability: float


class PredictResponse(BaseModel):
    cleaned_image: str
    cnn_features: list[float]
    n_classes: int
    prediction: str
    confidence: float
    top_predictions: list[TopPrediction]
    classical_prediction: str
    classical_confidence: float


class QubitOption(BaseModel):
    n_qubits: int
    ready: bool
    n_classes: Optional[int]
    val_accuracy: Optional[float] = None
    test_accuracy: Optional[float] = None


class ModelAccuracy(BaseModel):
    n_classes: Optional[int] = None
    val_accuracy: Optional[float] = None
    test_accuracy: Optional[float] = None


class ModelInfo(BaseModel):
    exported_at: Optional[str]
    qubit_counts: dict[str, ModelAccuracy]
    classical_baseline: Optional[ModelAccuracy]


class Limits(BaseModel):
    max_image_bytes: int


class HealthResponse(BaseModel):
    status: str
