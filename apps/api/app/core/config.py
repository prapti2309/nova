from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="NOVA_", extra="ignore")

    env: str = "development"
    database_url: str = "sqlite:///./nova.db"
    secret_key: str = "dev-only-change-in-production"
    session_ttl_days: int = 7
    session_cookie_secure: bool = False
    session_cookie_samesite: str = "lax"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    inference_service_url: str = ""
    upload_dir: str = "./uploads"
    lab_dataset_dir: str = "./lab_datasets"
    admin_email: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    email_from: str = "noreply@example.com"
    public_base_url: str = "http://localhost:5173"

    # Rate limiting (in-memory for single-instance; use shared Redis in multi-instance production)
    rate_limit_enabled: bool = True
    rate_limit_auth_max: int = 10
    rate_limit_auth_window_seconds: int = 60
    rate_limit_chat_max: int = 30
    rate_limit_chat_window_seconds: int = 60

    def validate_production(self) -> None:
        if self.env.strip().lower() != "production":
            return
        if not self.secret_key or self.secret_key == "dev-only-change-in-production" or len(self.secret_key) < 32:
            raise RuntimeError("NOVA_SECRET_KEY must be set to a strong secret (>=32 characters) in production.")
        if not self.session_cookie_secure:
            raise RuntimeError("NOVA_SESSION_COOKIE_SECURE must be true in production.")

    def is_admin_email(self, email: str) -> bool:
        configured = self.admin_email.strip().lower()
        if not configured:
            return False
        return email.strip().lower() == configured

    # Approved Specification v1.69 limits
    max_file_bytes: int = 15 * 1024 * 1024  # 15 MB
    max_pdf_pages: int = 100
    max_docs_per_conversation: int = 10
    context_token_budget: int = 2048
    malware_scan_enabled: bool = False
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_device: str = "cpu"
    embedding_batch_size: int = 16
    retrieval_top_k: int = 5
    retrieval_min_score: float = 0.25
    semantic_indexing_enabled: bool = False

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
