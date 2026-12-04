import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parent
BACKEND_MODELS_DIR = BACKEND_DIR / "models"

# The backend runs from website/backend, so the repo root (which holds the shared `src`
# package) is not importable by default. This is the one place that adds it.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from src import config as _shared_config  # noqa: E402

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

MANIFEST_PATH = BACKEND_MODELS_DIR / "manifest.json"

N_LAYERS_FALLBACK = 10
TOP_K = 5

# Request limits. A drawing from the canvas is ~10-30 KB; a phone photo is a few MB.
MAX_IMAGE_BYTES = int(os.getenv("MAX_IMAGE_BYTES", 5 * 1024 * 1024))
MAX_IMAGE_BASE64_CHARS = MAX_IMAGE_BYTES * 4 // 3 + 1024  # base64 overhead + "data:...;base64," prefix
MAX_BODY_BYTES = MAX_IMAGE_BASE64_CHARS + 1024  # plus the rest of the JSON body
def format_bytes(n):
    return f"{n / (1024 * 1024):g} MB" if n >= 1024 * 1024 else f"{n / 1024:g} KB"


MAX_IMAGE_PIXELS = int(os.getenv("MAX_IMAGE_PIXELS", 4096 * 4096))

# Load every model at startup so the first prediction isn't slow. Set WARMUP_MODELS=0 to skip.
WARMUP_MODELS = os.getenv("WARMUP_MODELS", "1") != "0"

CORS_ORIGINS = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "*").split(",")]
