import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    secret_key: str = os.getenv("APP_SECRET_KEY", "")
    ollama_host: str = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "gemma3:4b")
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    chroma_path: str = os.getenv("CHROMA_PATH", "./data/chroma")
    metadata_db: str = os.getenv("METADATA_DB", "./data/app.db")
    max_upload_mb: int = int(os.getenv("MAX_UPLOAD_MB", "10"))
    cors_origins: tuple[str, ...] = tuple(x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if x.strip())

settings = Settings()
if not settings.secret_key:
    # Development-only fallback. Production must set APP_SECRET_KEY.
    settings = Settings(secret_key="dev-only-change-this-secret")
