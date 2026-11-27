"""
config.py – SecureVault application configuration.

Loads all cryptographic keys and sensitive configuration from environment
variables (populated from .env in development via python-dotenv).
Secret keys are NEVER hardcoded in source code.
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).parent.resolve()


def _require_env(name: str) -> str:
    """Fetch a required environment variable or fail fast with a clear message."""
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(
            f"Missing required environment variable '{name}'. "
            f"Copy backend/.env.example to backend/.env and populate all keys."
        )
    return value


class Config:
    """Base configuration shared across environments."""

    # Flask session & CSRF signing key
    SECRET_KEY: str = _require_env("SECRET_KEY")

    # Dedicated JWT signing key (separate from Flask SECRET_KEY)
    JWT_SECRET_KEY: str = _require_env("JWT_SECRET_KEY")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRY_HOURS: int = int(os.environ.get("JWT_EXPIRY_HOURS", "24"))

    # Dedicated 256-bit (64 hex chars) Master Key-Encryption-Key (KEK) for
    # wrapping per-file AES-256-GCM Data Encryption Keys (DEKs).
    VAULT_MASTER_KEY_HEX: str = _require_env("VAULT_ENCRYPTION_MASTER_KEY")

    # Dedicated 256-bit (64 hex chars) secret key for HMAC-SHA256 metadata signing.
    # Strictly separated from encryption keys.
    VAULT_HMAC_KEY_HEX: str = _require_env("VAULT_HMAC_SECRET_KEY")

    # SQLite + SQLAlchemy ORM
    SQLALCHEMY_DATABASE_URI: str = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{BASE_DIR / 'securevault.db'}",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False
    SQLALCHEMY_ECHO: bool = False

    # Dedicated file storage paths
    STORAGE_DIR: Path = BASE_DIR / "storage"
    UPLOAD_DIR: Path = BASE_DIR / "storage" / "uploads"
    ENCRYPTED_DIR: Path = BASE_DIR / "storage" / "encrypted"

    # Maximum upload size: 32 MB
    MAX_CONTENT_LENGTH: int = 32 * 1024 * 1024

    # Strict allowlist of file extensions (lowercase, without dot)
    ALLOWED_EXTENSIONS: frozenset = frozenset({
        "txt", "pdf", "png", "jpg", "jpeg", "gif", "bmp", "webp",
        "doc", "docx", "xls", "xlsx", "ppt", "pptx",
        "csv", "json", "xml", "md", "zip", "tar", "gz",
    })

    # CORS origins for Next.js frontend
    CORS_ORIGINS: list = [
        origin.strip()
        for origin in os.environ.get(
            "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
        ).split(",")
        if origin.strip()
    ]

    # Argon2id password hashing parameters
    ARGON2_TIME_COST: int = 3
    ARGON2_MEMORY_COST: int = 65536   # 64 MiB
    ARGON2_PARALLELISM: int = 2
    ARGON2_HASH_LENGTH: int = 32
    ARGON2_SALT_LENGTH: int = 16

    # AES-256-GCM parameters
    AES_KEY_BYTES: int = 32           # 256-bit key
    AES_NONCE_BYTES: int = 12         # 96-bit nonce (NIST SP 800-38D standard)

    # HMAC-SHA256 parameters
    HMAC_KEY_BYTES: int = 32          # 256-bit key


class DevelopmentConfig(Config):
    """Local development settings."""
    DEBUG: bool = True


class ProductionConfig(Config):
    """Production settings."""
    DEBUG: bool = False


class TestingConfig(Config):
    """Test suite settings (uses in-memory SQLite)."""
    TESTING: bool = True
    DEBUG: bool = False
    SQLALCHEMY_DATABASE_URI: str = "sqlite:///:memory:"


_CONFIG_MAP = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}


def get_config(env_name: str = None):
    """Return the configuration class for FLASK_ENV (defaults to development)."""
    env = (env_name or os.environ.get("FLASK_ENV", "development")).lower()
    return _CONFIG_MAP.get(env, DevelopmentConfig)
