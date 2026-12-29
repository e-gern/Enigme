import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PACKAGE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.environ.get("FLASK_SECRET_KEY") or os.urandom(24)
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin")
    DATA_FILE = BASE_DIR / "data" / "data.json"
    LEGACY_DATA_FILE = BASE_DIR / "data.json"
    QR_PATH = PACKAGE_DIR / "static" / "qr_code.png"
    DEFAULT_LANG = "fr"
    HOST = os.environ.get("HOST", "0.0.0.0")
    PORT = int(os.environ.get("PORT", "5000"))
    DEBUG = os.environ.get("FLASK_DEBUG", "1") == "1"
