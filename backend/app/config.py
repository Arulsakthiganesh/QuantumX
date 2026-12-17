import os
from pydantic_settings import BaseSettings
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
IS_VERCEL = bool(os.environ.get("VERCEL"))
DEFAULT_DB_PATH = "/tmp/petition_triage.db" if IS_VERCEL else (BASE_DIR / "petition_triage.db").as_posix()


class Settings(BaseSettings):
    APP_NAME: str = "Petition Triage Engine for Citizen Grievances"
    APP_VERSION: str = "1.0.0"
    DATABASE_URL: str = f"sqlite:///{DEFAULT_DB_PATH}"
    SECRET_KEY: str = "dev-secret-key-change-in-production-hacknorth-1-3"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    CORS_ORIGINS: str = "*" if IS_VERCEL else "http://localhost:5173,http://127.0.0.1:5173"

    # AI / ML settings
    ENABLE_TRANSFORMER_MODELS: bool = False if IS_VERCEL else True
    INDICBERT_MODEL: str = "ai4bharat/indic-bert"
    INDICTRANS_MODEL: str = "ai4bharat/indictrans2-indic-en-dist-200M"
    EMBEDDING_MODEL: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    DUPLICATE_SIMILARITY_THRESHOLD: float = 0.72
    MAX_UPLOAD_SIZE_MB: int = 5

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
