"""Application configuration. Settings come from environment variables or .env."""
import os
import secrets
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def load_secret_key(instance_dir):
    """Use SECRET_KEY if set; otherwise create a random one and keep it in instance/."""
    key = os.environ.get("SECRET_KEY")
    if key:
        return key
    path = Path(instance_dir) / "secret_key"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(secrets.token_hex(32), encoding="utf-8")
    return path.read_text(encoding="utf-8").strip()


class Config:
    INSTANCE_DIR = BASE_DIR / "instance"
    DATABASE = os.environ.get("DATABASE_PATH") or str(BASE_DIR / "instance" / "pharmaassist.db")
    UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER") or str(BASE_DIR / "instance" / "uploads")
    ALLOWED_UPLOAD_EXTENSIONS = {"png", "jpg", "jpeg", "pdf"}
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE") == "1"  # needs HTTPS
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)

    CSRF_ENABLED = True
    SEED_SAMPLE_DATA = os.environ.get("SEED_SAMPLE_DATA", "1") == "1"

    LOGIN_MAX_FAILURES = 5
    LOGIN_LOCK_SECONDS = 300

    ADHERENCE_THRESHOLD = 80   # percent; below this a patient needs attention
    ADHERENCE_DAYS = 30
    REFILL_WINDOW_DAYS = 7
    EXPIRY_WINDOW_DAYS = 90
