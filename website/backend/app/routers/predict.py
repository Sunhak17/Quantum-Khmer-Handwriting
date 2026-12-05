from fastapi import APIRouter, HTTPException

from app.core import config
from app.schemas.predict import HealthResponse, Limits, ModelInfo, PredictRequest, PredictResponse, QubitOption
from app.services import inference

router = APIRouter(prefix="/api")

@router.get("/health", response_model=HealthResponse)
def health():
    return {"status": "ok"}


@router.get("/qubit-options", response_model=list[QubitOption])
def qubit_options():
    return inference.available_qubit_options()

@router.get("/limits", response_model=Limits)
def limits():
    return {"max_image_bytes": config.MAX_IMAGE_BYTES}

@router.get("/model-info", response_model=ModelInfo)
def model_info():
    return inference.model_info()

@router.post("/predict", response_model=PredictResponse)
def predict(req: PredictRequest):
    try:
        return inference.predict_drawing(req.image, req.n_qubits)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))