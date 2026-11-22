"""
LegalMetro Verify — Configuration
Loads settings from environment variables (with .env support via python-dotenv).
Never hardcode secrets here.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings:
    BASE_DIR: Path = BASE_DIR

    # App
    APP_NAME: str = "LegalMetro Verify"
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "CHANGE_ME_IN_PRODUCTION")

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR}/legalmetro.db")

    # JWT
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

    # Private key paths for Ed25519 signing — LOAD FROM .env, never hardcode
    PRIVATE_KEY_PATH: str = os.getenv("PRIVATE_KEY_PATH", str(BASE_DIR / "certs" / "private_key.pem"))
    PUBLIC_KEY_PATH: str = os.getenv("PUBLIC_KEY_PATH", str(BASE_DIR / "certs" / "public_key.pem"))

    # Certificate base URL for QR codes (change in production)
    BASE_URL: str = os.getenv("BASE_URL", "http://localhost:8000")

    # Certificate validity in days
    CERT_VALIDITY_DAYS: int = int(os.getenv("CERT_VALIDITY_DAYS", "365"))


settings = Settings()
