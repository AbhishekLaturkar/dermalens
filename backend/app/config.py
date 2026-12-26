import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
MODELS_DIR = Path(os.getenv("MODELS_DIR", str(BASE_DIR / "models")))
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data")))

DB_PATH = DATA_DIR / "dermalens.db"
CLINICAL_MODEL_PATH = MODELS_DIR / "clinical_model.joblib"
IMAGE_MODEL_PATH = MODELS_DIR / "image_model.pt"
METRICS_PATH = MODELS_DIR / "metrics.json"

_DEFAULT_ORIGINS = (
    "http://localhost:3000,http://127.0.0.1:3000,"
    "http://localhost:5500,http://127.0.0.1:5500,"
    "http://localhost:8080,http://127.0.0.1:8080,"
    "https://pk-project2.vercel.app,https://dermalens-main.vercel.app,"
    "https://dermalens-x.vercel.app"
)
ALLOWED_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv("ALLOWED_ORIGINS", _DEFAULT_ORIGINS).split(",")
    if origin.strip()
]
