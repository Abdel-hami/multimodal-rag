from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

SOURCE_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = SOURCE_DIR.parent if SOURCE_DIR.name == "src" else SOURCE_DIR


class Config(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    APP_NAME: str = "Multimodal RAG"
    VERSION: str = "0.1.0"
    DATA_DIR: Path = SOURCE_DIR / "assets"
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]
    FILE_ALLOWED_EXTENSIONS: list[str] = [
        "text/plain", "application/pdf", "text/csv", "text/tab-separated-values",
        "application/vnd.ms-excel",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "image/png", "image/jpeg", "image/webp", "image/bmp", "image/tiff",
    ]
    FILE_MAX_SIZE: int = Field(default=10, gt=0)
    FILE_DEFAULT_CHUNK_SIZE: int = Field(default=512000, gt=0)

    POSTGRES_USERNAME: str = "multimodal_rag"
    POSTGRES_PASSWORD: str = "change-me"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = Field(default=5544, gt=0, le=65535)
    POSTGRES_MAIN_DATABASE: str = "multimodal_rag"

    GENERATION_BACKEND: Literal["openai", "cohere"] = "openai"
    EMBEDDING_BACKEND: Literal["openai", "cohere"] = "openai"
    OPENAI_API_KEY: str | None = None
    OPENAI_API_URL: str | None = None
    COHERE_API_KEY: str | None = None
    MISTRAL_API_KEY: str | None = None
    GROQ_API_KEY: str | None = None
    GENERATION_MODEL_ID: str = "gpt-4o-mini"
    EMBEDDING_MODEL_ID: str = "text-embedding-3-small"
    EMBEDDING_MODEL_SIZE: int = Field(default=1536, gt=0)
    INPUT_DAFAULT_MAX_CHARACTERS: int = Field(default=12000, gt=0)
    GENERATION_DAFAULT_MAX_TOKENS: int = Field(default=500, gt=0)
    GENERATION_DAFAULT_TEMPERATURE: float = Field(default=0.1, ge=0, le=2)

    RAGAS_GROQ_PROVIDER: str = "groq"
    RAGAS_MISTRAL_PROVIDER: str = "mistral"
    RAGAS_OPENAI_PROVIDER: str = "openai"
    VECTOR_DB_BACKEND: Literal["pgvector", "qdrant"] = "pgvector"
    VECTOR_DB_PATH: str = "qdrant_db"
    VECTOR_DB_DISTANCE_METHOD: Literal["cosine", "dot"] = "cosine"
    DEFAULT_PGVECTOR_INDEX_THRESHOLD: int = Field(default=100, ge=1)
    PRIMARY_LANG: str = "en"
    DEFAULT_LANG: str = "en"

    @field_validator("GENERATION_BACKEND", "EMBEDDING_BACKEND", "VECTOR_DB_BACKEND", mode="before")
    @classmethod
    def normalize_provider(cls, value):
        return value.lower() if isinstance(value, str) else value

    @field_validator("DATA_DIR", mode="after")
    @classmethod
    def resolve_data_dir(cls, value):
        return value if value.is_absolute() else PROJECT_ROOT / value

    def postgres_url(self, driver: str = "postgresql+asyncpg") -> URL:
        return URL.create(
            drivername=driver, username=self.POSTGRES_USERNAME,
            password=self.POSTGRES_PASSWORD, host=self.POSTGRES_HOST,
            port=self.POSTGRES_PORT, database=self.POSTGRES_MAIN_DATABASE,
        )


@lru_cache()
def get_config() -> Config:
    return Config()
