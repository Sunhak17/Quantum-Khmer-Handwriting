import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parent
BACKEND_MODELS_DIR = BACKEND_DIR / "models"

sys.path.insert(0, str(ROOT))
from src import config as _shared_config

IMG_HEIGHT = _shared_config.IMG_HEIGHT
IMG_WIDTH = _shared_config.IMG_WIDTH
QUBIT_SIZES = _shared_config.QUBIT_SIZES
FEATURES_DIR = _shared_config.FEATURES_DIR
CLASSICAL_MODELS_DIR_RESEARCH = _shared_config.CLASSICAL_MODELS_DIR
QUANTUM_MODELS_DIR_RESEARCH = _shared_config.QUANTUM_MODELS_DIR

USE_BACKEND_BUNDLE = BACKEND_MODELS_DIR.exists() and any(BACKEND_MODELS_DIR.iterdir())
CLASSICAL_MODELS_DIR = BACKEND_MODELS_DIR / "classical" if USE_BACKEND_BUNDLE else CLASSICAL_MODELS_DIR_RESEARCH
QUANTUM_MODELS_DIR = BACKEND_MODELS_DIR / "quantum" if USE_BACKEND_BUNDLE else QUANTUM_MODELS_DIR_RESEARCH
LABEL_MAP_PATH = BACKEND_MODELS_DIR / "label_map.json" if USE_BACKEND_BUNDLE else _shared_config.LABEL_MAP_PATH
BASELINE_CNN_PATH = CLASSICAL_MODELS_DIR / "cnn_baseline.pt"

N_LAYERS_FALLBACK = 10
TOP_K = 5

CORS_ORIGINS = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "*").split(",")]
