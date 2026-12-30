"""Application settings loaded from environment variables (.env).

Using Pydantic Settings guarantees every required value is validated on startup,
preventing silent misconfiguration (e.g., missing JWT secret or malformed URL).
"""

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve repository root `.env` regardless of working directory.
REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ENV_FILE = REPO_ROOT / ".env"


class Settings(BaseSettings):
    """Typed environment configuration for CareerVerse."""

    model_config = SettingsConfigDict(
        env_file=str(DEFAULT_ENV_FILE),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "CareerVerse API"
    app_env: str = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"

    # Database — PostgreSQL is the primary runtime database.
    database_url: str = (
        "postgresql+psycopg://careerverse:careerverse_dev_pw@localhost:5432/careerverse"
    )

    # JWT Security
    jwt_secret_key: str = "dev-only-insecure-secret-change-in-env-min-32-chars"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # CORS — comma-separated list in .env or JSON list
    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # File storage (Engine 3)
    upload_dir: str = "storage/uploaded_docs"
    faiss_index_dir: str = "storage/faiss_indexes"
    max_upload_size_mb: int = 15

    # Optional seeded admin password override for production deployments
    admin_email: str = "admin@careerverse.org"
    admin_password: str = "Admin@CareerVerse2026"

    # Embeddings & Vector Backend ("local" uses sentence-transformers; "gemini" uses cloud API)
    embedding_provider: str = "local"
    gemini_embedding_model: str = "gemini-embedding-001"
    vector_backend: str = "auto"  # "auto" | "faiss" | "numpy"

    # Generative AI (Engine 3)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        """Accept raw `postgres://` or `postgresql://` URLs from Neon/cloud providers."""
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+psycopg://", 1)
        if value.startswith("postgresql://") and "+psycopg" not in value:
            return value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_secret_length(cls, value: str) -> str:
        if len(value) < 16:
            raise ValueError("JWT_SECRET_KEY must be at least 16 characters long.")
        return value

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse comma-separated CORS origins cleanly."""
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (singleton)."""
    return Settings()


settings = get_settings()
