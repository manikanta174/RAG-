import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    APP_ENV: str = "development"
    APP_NAME: str = "LoanVerify RAG"
    DEBUG: bool = True
    PORT: int = 8000
    HOST: str = "0.0.0.0"
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000"
    ]

    # Security & Tokens
    SECRET_KEY: str = "loanverify_rag_super_secret_production_key_replace_in_prod_2026_xyz"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    IDLE_SESSION_TIMEOUT_MINUTES: int = 15
    MAX_FAILED_LOGIN_ATTEMPTS: int = 5
    LOCKOUT_DURATION_MINUTES: int = 30
    FIELD_ENCRYPTION_KEY: str = "vX4hZ82gR9k5fL1wM7bQ6sD3tN0yP4cA2eG8iK5mO7o="

    # File Constraints per SRS
    MIN_FILE_MB: int = 5
    MAX_FILE_MB: int = 20
    ALLOWED_EXTENSIONS: List[str] = ["pdf", "png", "jpg", "jpeg"]

    # -----------------------------------------------------------------------
    # Database - Supabase PostgreSQL (primary) or SQLite (fallback/dev)
    # -----------------------------------------------------------------------
    DATABASE_URL: str = "sqlite:///./loanverify.db"

    # Supabase project credentials (for direct REST/Storage if required)
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""

    # Redis & Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"

    # Vector DB
    VECTOR_STORE_PROVIDER: str = "memory"  # memory, qdrant, pgvector, pinecone, weaviate
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_COLLECTION: str = "loanverify_kb"

    # Storage
    FILE_STORAGE_PROVIDER: str = "local"  # local, s3, minio
    LOCAL_STORAGE_DIR: str = "./storage/uploads"
    KB_STORAGE_DIR: str = "./storage/kb"
    S3_ENDPOINT: str = "http://localhost:9000"
    S3_ACCESS_KEY: str = "minioadmin"
    S3_SECRET_KEY: str = "minioadmin"
    S3_BUCKET: str = "loanverify-documents"
    S3_REGION: str = "us-east-1"

    # -----------------------------------------------------------------------
    # AI / LLM - Groq Cloud (default) | Claude (legacy) | Mock (dev)
    # -----------------------------------------------------------------------
    LLM_PROVIDER: str = "mock"  # groq, claude, mock
    # Groq
    GROQ_API_KEY: str = "gsk_mock_key"
    GROQ_MODEL: str = "llama-3.3-70b-versatile"  # llama-3.1-8b-instant, mixtral-8x7b-32768
    # Anthropic (kept for compatibility)
    ANTHROPIC_API_KEY: str = "sk-ant-mock-key"
    ANTHROPIC_MODEL: str = "claude-3-7-sonnet-20250219"
    # Shared
    LLM_TEMPERATURE: float = 0.0

    # Embedding
    EMBEDDING_PROVIDER: str = "mock"  # mock, sentence_transformers, cloud
    EMBEDDING_MODEL_NAME: str = "all-MiniLM-L6-v2"

    # OCR Provider
    OCR_PROVIDER: str = "default"

    # Credit Bureau
    CREDIT_BUREAU_PROVIDER: str = "mock"

    # Auth Provider
    AUTH_PROVIDER: str = "local"  # local, oidc

    # Email
    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 1025
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = "no-reply@loanverify-rag.nbfe.org"

    # Compliance
    DATA_RETENTION_DAYS: int = 2555

    class Config:
        env_file = ".env"
        extra = "allow"

settings = Settings()

# In Vercel serverless environments, the deployment bundle directory is read-only;
# redirect relative storage and SQLite fallback paths to /tmp.
if os.getenv("VERCEL"):
    if settings.LOCAL_STORAGE_DIR.startswith("./"):
        settings.LOCAL_STORAGE_DIR = "/tmp/storage/uploads"
    if settings.KB_STORAGE_DIR.startswith("./"):
        settings.KB_STORAGE_DIR = "/tmp/storage/kb"
    if settings.DATABASE_URL.startswith("sqlite:///./"):
        settings.DATABASE_URL = "sqlite:////tmp/loanverify.db"
    for vercel_host in (os.getenv("VERCEL_URL"), os.getenv("VERCEL_PROJECT_PRODUCTION_URL")):
        if vercel_host:
            origin = f"https://{vercel_host}"
            if origin not in settings.CORS_ORIGINS:
                settings.CORS_ORIGINS.append(origin)

# Ensure local storage directories exist
for _dir in (settings.LOCAL_STORAGE_DIR, settings.KB_STORAGE_DIR):
    try:
        os.makedirs(_dir, exist_ok=True)
    except OSError:
        pass
