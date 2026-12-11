"""
LegalMetro Verify — Configuration
Loads settings from environment variables (with .env support via python-dotenv).
Never hardcode secrets here.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def _resolve_backend_path(raw_path: str) -> str:
    """Resolve relative paths against BASE_DIR (backend/) regardless of CWD."""
    p = Path(raw_path)
    return str(p if p.is_absolute() else (BASE_DIR / p).resolve())


def _resolve_database_url(raw_url: str) -> str:
    """Resolve relative SQLite URLs (sqlite:///./...) against BASE_DIR."""
    prefix = "sqlite:///./"
    if raw_url.startswith(prefix):
        rel = raw_url[len(prefix):]
        return f"sqlite:///{(BASE_DIR / rel).resolve().as_posix()}"
    return raw_url


def _parse_cors_origins(raw: str, base_url: str) -> list[str]:
    """Parse comma-separated CORS origins, stripping wildcards and appending BASE_URL."""
    origins = [o.strip().rstrip("/") for o in raw.split(",") if o.strip() and o.strip() != "*"]
    normalized_base = base_url.strip().rstrip("/")
    if normalized_base.startswith(("http://", "https://")) and normalized_base not in origins:
        origins.append(normalized_base)
    return origins


def to_storage_relative_path(path: str | Path) -> str:
    """Convert an absolute path under BASE_DIR to a POSIX relative path for DB storage."""
    p = Path(path).resolve()
    try:
        return p.relative_to(BASE_DIR.resolve()).as_posix()
    except ValueError:
        return p.as_posix()


def resolve_storage_path(stored_path: str | Path) -> Path:
    """Resolve a stored relative (or legacy absolute) path under BASE_DIR."""
    p = Path(stored_path)
    if p.is_absolute():
        return p
    return (BASE_DIR / p).resolve()


class Settings:
    BASE_DIR: Path = BASE_DIR

    # App
    APP_NAME: str = "LegalMetro Verify"
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "CHANGE_ME_IN_PRODUCTION")

    # Database
    DATABASE_URL: str = _resolve_database_url(
        os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'legalmetro.db'}")
    )

    # JWT
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

    # Private key paths for Ed25519 signing — LOAD FROM .env, never hardcode
    PRIVATE_KEY_PATH: str = _resolve_backend_path(
        os.getenv("PRIVATE_KEY_PATH", str(BASE_DIR / "certs" / "private_key.pem"))
    )
    PUBLIC_KEY_PATH: str = _resolve_backend_path(
        os.getenv("PUBLIC_KEY_PATH", str(BASE_DIR / "certs" / "public_key.pem"))
    )

    # Certificate base URL for QR codes (change in production)
    BASE_URL: str = os.getenv("BASE_URL", "http://localhost:8000")

    # Allowed CORS origins (comma-separated in .env; never '*' with credentials)
    CORS_ORIGINS: list[str] = _parse_cors_origins(
        os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000,http://localhost:8000"),
        BASE_URL,
    )

    # Certificate validity in days
    CERT_VALIDITY_DAYS: int = int(os.getenv("CERT_VALIDITY_DAYS", "365"))


settings = Settings()
