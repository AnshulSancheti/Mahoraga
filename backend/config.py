from pydantic_settings import BaseSettings, SettingsConfigDict


PLACEHOLDER_VALUES = {"", "...", "changeme", "your@email.com"}


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://postgres:changeme@postgres:5432/vidpipeline"

    # Redis / Celery
    redis_url: str = "redis://redis:6379/0"
    celery_concurrency: int = 1
    celery_task_time_limit_seconds: int = 1800
    celery_task_soft_time_limit_seconds: int = 1500

    # AI provider
    ai_provider: str = "anthropic"       # "anthropic" or "openai"
    openai_api_key: str = ""
    openai_model: str = "gpt-5.4-mini"

    # API Keys
    anthropic_api_key: str = ""
    assemblyai_api_key: str = ""
    shotstack_api_key: str = ""
    shotstack_env: str = "stage"   # "stage" or "v1" (production)

    # Storage
    storage_type: str = "local"          # "local", "db", "r2", or "s3"
    local_storage_path: str = "/app/storage"

    # Cloudflare R2
    r2_account_id: str = ""
    r2_access_key_id: str = ""
    r2_secret_access_key: str = ""
    r2_bucket: str = ""
    r2_public_url: str = ""              # e.g. https://pub-xxx.r2.dev

    # AWS S3
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_s3_bucket: str = ""
    aws_region: str = "us-east-1"
    aws_s3_public_url: str = ""          # e.g. https://my-bucket.s3.amazonaws.com

    # App limits
    max_file_size_mb: int = 500
    file_ttl_hours: int = 24
    max_shorts: int = 3
    allowed_origins: str = "*"
    require_auth: bool = False
    app_api_key: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    def allowed_origins_list(self) -> list[str]:
        values = [origin.strip() for origin in self.allowed_origins.split(",")]
        return [origin for origin in values if origin]

    def validate_runtime(self) -> None:
        errors: list[str] = []
        provider = (self.ai_provider or "").lower()
        storage_type = (self.storage_type or "").lower()

        if provider not in {"anthropic", "openai"}:
            errors.append("AI_PROVIDER must be 'anthropic' or 'openai'")
        if provider == "openai" and _is_placeholder(self.openai_api_key):
            errors.append("OPENAI_API_KEY is required when AI_PROVIDER=openai")
        if provider == "anthropic" and _is_placeholder(self.anthropic_api_key):
            errors.append("ANTHROPIC_API_KEY is required when AI_PROVIDER=anthropic")
        if _is_placeholder(self.assemblyai_api_key):
            errors.append("ASSEMBLYAI_API_KEY is required")

        if storage_type not in {"local", "db", "r2", "s3"}:
            errors.append("STORAGE_TYPE must be one of: local, db, r2, s3")
        if storage_type == "r2":
            _require_fields(
                errors,
                {
                    "R2_ACCOUNT_ID": self.r2_account_id,
                    "R2_ACCESS_KEY_ID": self.r2_access_key_id,
                    "R2_SECRET_ACCESS_KEY": self.r2_secret_access_key,
                    "R2_BUCKET": self.r2_bucket,
                    "R2_PUBLIC_URL": self.r2_public_url,
                },
            )
            if "pub-xxx" in self.r2_public_url:
                errors.append("R2_PUBLIC_URL must not use the placeholder pub-xxx domain")
        if storage_type == "s3":
            _require_fields(
                errors,
                {
                    "AWS_ACCESS_KEY_ID": self.aws_access_key_id,
                    "AWS_SECRET_ACCESS_KEY": self.aws_secret_access_key,
                    "AWS_S3_BUCKET": self.aws_s3_bucket,
                },
            )

        if self.max_file_size_mb <= 0:
            errors.append("MAX_FILE_SIZE_MB must be greater than 0")
        if self.max_shorts <= 0:
            errors.append("MAX_SHORTS must be greater than 0")
        if self.require_auth and _is_placeholder(self.app_api_key):
            errors.append("APP_API_KEY is required when REQUIRE_AUTH=true")

        if errors:
            raise ValueError("; ".join(errors))


def _is_placeholder(value: str | None) -> bool:
    if value is None:
        return True
    clean = value.strip()
    return clean in PLACEHOLDER_VALUES or clean.endswith("...")


def _require_fields(errors: list[str], values: dict[str, str]) -> None:
    for name, value in values.items():
        if _is_placeholder(value):
            errors.append(f"{name} is required")


settings = Settings()
