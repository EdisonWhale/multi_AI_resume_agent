"""Application configuration management."""

import os
from functools import lru_cache
from typing import Any, Dict, List, Optional, Union

from pydantic import Field, validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    """Database configuration."""
    
    url: str = Field(..., description="Database connection URL")
    echo: bool = Field(False, description="Echo SQL queries")
    pool_size: int = Field(10, description="Connection pool size")
    max_overflow: int = Field(20, description="Max overflow connections")
    
    model_config = SettingsConfigDict(env_prefix="DATABASE_")


class RedisSettings(BaseSettings):
    """Redis configuration."""
    
    url: str = Field("redis://localhost:6379/0", description="Redis connection URL")
    cache_ttl: int = Field(3600, description="Default cache TTL in seconds")
    
    model_config = SettingsConfigDict(env_prefix="REDIS_")


class QdrantSettings(BaseSettings):
    """Qdrant vector database configuration."""
    
    url: str = Field("http://localhost:6333", description="Qdrant server URL")
    api_key: Optional[str] = Field(None, description="Qdrant API key")
    collection_name: str = Field("resume_embeddings", description="Default collection name")
    
    model_config = SettingsConfigDict(env_prefix="QDRANT_")


class S3Settings(BaseSettings):
    """S3/MinIO object storage configuration."""
    
    bucket_name: str = Field(..., description="S3 bucket name")
    region: str = Field("us-east-1", description="S3 region")
    access_key_id: str = Field(..., description="S3 access key ID")
    secret_access_key: str = Field(..., description="S3 secret access key")
    endpoint_url: Optional[str] = Field(None, description="S3 endpoint URL (for MinIO)")
    
    model_config = SettingsConfigDict(env_prefix="S3_")


class OpenAISettings(BaseSettings):
    """OpenAI API configuration."""
    
    api_key: str = Field(..., description="OpenAI API key")
    model: str = Field("gpt-4-turbo-preview", description="Default GPT model")
    embedding_model: str = Field("text-embedding-3-large", description="Embedding model")
    max_tokens: int = Field(4096, description="Max tokens per request")
    temperature: float = Field(0.7, description="Sampling temperature")
    
    model_config = SettingsConfigDict(env_prefix="OPENAI_")
    
    @validator("temperature")
    def validate_temperature(cls, v: float) -> float:
        """Validate temperature is in valid range."""
        if not 0.0 <= v <= 2.0:
            raise ValueError("Temperature must be between 0.0 and 2.0")
        return v


class LocalLLMSettings(BaseSettings):
    """Local LLM configuration for cost optimization."""
    
    use_local: bool = Field(False, description="Use local LLM instead of OpenAI")
    base_url: str = Field("http://localhost:8080", description="Local LLM server URL")
    model: str = Field("mistral-7b-instruct", description="Local model name")
    
    model_config = SettingsConfigDict(env_prefix="LOCAL_LLM_")


class LangGraphSettings(BaseSettings):
    """LangGraph workflow configuration."""
    
    checkpointer: str = Field("postgres", description="Checkpointer backend")
    thread_ttl: int = Field(86400, description="Thread TTL in seconds")
    
    model_config = SettingsConfigDict(env_prefix="LANGGRAPH_")


class ProcessingSettings(BaseSettings):
    """Document processing configuration."""
    
    max_file_size_mb: int = Field(10, description="Max file size in MB")
    supported_file_types: List[str] = Field(
        ["pdf", "docx", "txt", "png", "jpg", "jpeg"],
        description="Supported file types"
    )
    ocr_enabled: bool = Field(True, description="Enable OCR processing")
    tesseract_cmd: str = Field("tesseract", description="Tesseract command path")
    
    model_config = SettingsConfigDict(env_prefix="")


class ScrapingSettings(BaseSettings):
    """Job description scraping configuration."""
    
    enabled: bool = Field(True, description="Enable JD scraping")
    rate_limit_per_hour: int = Field(100, description="Rate limit per hour")
    playwright_headless: bool = Field(True, description="Run Playwright headless")
    
    model_config = SettingsConfigDict(env_prefix="JD_")


class ObservabilitySettings(BaseSettings):
    """Observability and monitoring configuration."""
    
    langfuse_secret_key: Optional[str] = Field(None, description="Langfuse secret key")
    langfuse_public_key: Optional[str] = Field(None, description="Langfuse public key")
    langfuse_host: str = Field("https://cloud.langfuse.com", description="Langfuse host")
    
    sentry_dsn: Optional[str] = Field(None, description="Sentry DSN")
    sentry_environment: str = Field("development", description="Sentry environment")
    
    otel_service_name: str = Field("resume-ai", description="OpenTelemetry service name")
    otel_exporter_endpoint: str = Field(
        "http://localhost:4318", 
        description="OTEL exporter endpoint"
    )
    
    model_config = SettingsConfigDict(env_prefix="")


class AuthSettings(BaseSettings):
    """Authentication configuration."""
    
    jwt_secret_key: str = Field(..., description="JWT secret key")
    jwt_algorithm: str = Field("HS256", description="JWT algorithm")
    jwt_expire_minutes: int = Field(30, description="JWT expiration time")
    refresh_token_expire_days: int = Field(7, description="Refresh token expiration")
    
    model_config = SettingsConfigDict(env_prefix="JWT_")


class RateLimitSettings(BaseSettings):
    """Rate limiting configuration."""
    
    requests_per_minute: int = Field(60, description="Requests per minute")
    burst: int = Field(10, description="Burst limit")
    
    model_config = SettingsConfigDict(env_prefix="RATE_LIMIT_")


class WorkflowSettings(BaseSettings):
    """Workflow processing limits."""
    
    max_concurrent_workflows: int = Field(5, description="Max concurrent workflows")
    timeout_minutes: int = Field(30, description="Workflow timeout in minutes")
    agent_timeout_seconds: int = Field(120, description="Agent timeout in seconds")
    
    model_config = SettingsConfigDict(env_prefix="")


class FeatureFlags(BaseSettings):
    """Feature flags configuration."""
    
    enable_pii_detection: bool = Field(True, description="Enable PII detection")
    enable_fact_checking: bool = Field(True, description="Enable fact checking")
    enable_metrics_collection: bool = Field(True, description="Enable metrics collection")
    
    model_config = SettingsConfigDict(env_prefix="ENABLE_")


class Settings(BaseSettings):
    """Main application settings."""
    
    # Application
    app_name: str = Field("resume-ai", description="Application name")
    app_version: str = Field("0.1.0", description="Application version")
    app_description: str = Field(
        "AI-powered resume optimization platform",
        description="Application description"
    )
    debug: bool = Field(False, description="Debug mode")
    log_level: str = Field("INFO", description="Logging level")
    secret_key: str = Field(..., description="Application secret key")
    
    # API
    api_host: str = Field("0.0.0.0", description="API host")
    api_port: int = Field(8000, description="API port")
    api_prefix: str = Field("/api/v1", description="API prefix")
    cors_origins: List[str] = Field(
        ["http://localhost:3000"],
        description="CORS allowed origins"
    )
    
    # Nested settings
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    qdrant: QdrantSettings = Field(default_factory=QdrantSettings)
    s3: S3Settings = Field(default_factory=S3Settings)
    openai: OpenAISettings = Field(default_factory=OpenAISettings)
    local_llm: LocalLLMSettings = Field(default_factory=LocalLLMSettings)
    langgraph: LangGraphSettings = Field(default_factory=LangGraphSettings)
    processing: ProcessingSettings = Field(default_factory=ProcessingSettings)
    scraping: ScrapingSettings = Field(default_factory=ScrapingSettings)
    observability: ObservabilitySettings = Field(default_factory=ObservabilitySettings)
    auth: AuthSettings = Field(default_factory=AuthSettings)
    rate_limit: RateLimitSettings = Field(default_factory=RateLimitSettings)
    workflow: WorkflowSettings = Field(default_factory=WorkflowSettings)
    features: FeatureFlags = Field(default_factory=FeatureFlags)
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    @validator("log_level")
    def validate_log_level(cls, v: str) -> str:
        """Validate log level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Log level must be one of {valid_levels}")
        return v.upper()
    
    @validator("cors_origins", pre=True)
    def parse_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        """Parse CORS origins from string or list."""
        if isinstance(v, str):
            # Handle JSON string format: '["http://localhost:3000"]'
            if v.startswith("[") and v.endswith("]"):
                import json
                return json.loads(v)
            # Handle comma-separated format: "http://localhost:3000,http://localhost:8080"
            return [origin.strip() for origin in v.split(",")]
        return v


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings."""
    return Settings()


# Global settings instance
settings = get_settings()