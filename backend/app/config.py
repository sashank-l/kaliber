from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql+asyncpg://postgres:password@localhost:5432/kaliber"
    sync_database_url: str = "postgresql://postgres:password@localhost:5432/kaliber"

    # Redis / Celery
    redis_url: str = "redis://localhost:6379/0"

    # AWS
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region: str = "us-east-1"
    s3_bucket: str = "kaliber-resumes"

    # AI keys
    anthropic_api_key: str = ""
    deepgram_api_key: str = ""
    elevenlabs_api_key: str = ""

    # Email
    sendgrid_api_key: str = ""
    email_from: str = "noreply@kaliber.ai"

    # Auth
    jwt_secret: str = "changeme_super_secret_key"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 43200  # 30 days

    # CORS
    frontend_url: str = "http://localhost:3000"

    class Config:
        env_file = ".env"


settings = Settings()
