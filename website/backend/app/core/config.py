import os
import sys
from pathlib import Path

from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = APP_DIR.parent
ROOT = BACKEND_DIR.parents[1]
BACKEND_MODELS_DIR = APP_DIR / "models"
METADATA_DIR = BACKEND_MODELS_DIR / "metadata"

load_dotenv(BACKEND_DIR / ".env")

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from src import config as _shared_config

IMG_HEIGHT = _shared_config.IMG_HEIGHT
IMG_WIDTH = _shared_config.IMG_WIDTH
QUBIT_SIZES = _shared_config.QUBIT_SIZES
CLASSICAL_MODELS_DIR_RESEARCH = _shared_config.CLASSICAL_MODELS_DIR
QUANTUM_MODELS_DIR_RESEARCH = _shared_config.QUANTUM_MODELS_DIR

USE_BACKEND_BUNDLE = BACKEND_MODELS_DIR.exists() and any(BACKEND_MODELS_DIR.iterdir())
CLASSICAL_MODELS_DIR = BACKEND_MODELS_DIR / "classical" if USE_BACKEND_BUNDLE else CLASSICAL_MODELS_DIR_RESEARCH
QUANTUM_MODELS_DIR = BACKEND_MODELS_DIR / "quantum" if USE_BACKEND_BUNDLE else QUANTUM_MODELS_DIR_RESEARCH
LABEL_MAP_PATH = METADATA_DIR / "label_map.json" if USE_BACKEND_BUNDLE else _shared_config.LABEL_MAP_PATH
BASELINE_CNN_PATH = CLASSICAL_MODELS_DIR / "cnn_baseline.pt"

MANIFEST_PATH = METADATA_DIR / "manifest.json"

TOP_K = 5

MAX_IMAGE_BYTES = int(os.getenv("MAX_IMAGE_BYTES", 5 * 1024 * 1024))
MAX_IMAGE_BASE64_CHARS = MAX_IMAGE_BYTES * 4 // 3 + 1024
MAX_BODY_BYTES = MAX_IMAGE_BASE64_CHARS + 1024
def format_bytes(n):
    return f"{n / (1024 * 1024):g} MB" if n >= 1024 * 1024 else f"{n / 1024:g} KB"

MAX_IMAGE_PIXELS = int(os.getenv("MAX_IMAGE_PIXELS", 4096 * 4096))

WARMUP_MODELS = os.getenv("WARMUP_MODELS", "1") != "0"

CORS_ORIGINS = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "*").split(",")]
