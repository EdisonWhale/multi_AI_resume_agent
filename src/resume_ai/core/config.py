"""Application configuration management."""

import os
from functools import lru_cache
from typing import Any, Dict, List, Optional, Union

from pydantic import Field, validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    """Database configuration."""
    
    url: str = Field(
        "sqlite+aiosqlite:///./data/resume_ai.db", 
        description="Database connection URL"
    )
    echo: bool = Field(False, description="Echo SQL queries")
    pool_size: int = Field(10, description="Connection pool size")
    max_overflow: int = Field(20, description="Max overflow connections")
    
    model_config = SettingsConfigDict(env_prefix="DATABASE_")




class QdrantSettings(BaseSettings):
    """Qdrant vector database configuration."""
    
    url: str = Field("http://localhost:6333", description="Qdrant server URL")
    api_key: Optional[str] = Field(None, description="Qdrant API key")
    collection_name: str = Field("resume_embeddings", description="Default collection name")
    
    model_config = SettingsConfigDict(env_prefix="QDRANT_")




class OpenAISettings(BaseSettings):
    """OpenAI API configuration."""
    
    api_key: str = Field(
        default_factory=lambda: os.getenv("OPENAI_API_KEY", ""), 
        description="OpenAI API key - must be set via OPENAI_API_KEY environment variable"
    )
    model: str = Field("gpt-4o", description="Default GPT model")
    embedding_model: str = Field("text-embedding-3-large", description="Embedding model")
    max_tokens: int = Field(4096, description="Max tokens per request")
    temperature: float = Field(0.1, description="Sampling temperature")
    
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
    
    # PostgresSaver specific settings
    postgres_table_name: str = Field("checkpoints", description="Checkpoints table name")
    postgres_saver_schema: str = Field("public", description="Database schema for checkpoints")
    
    # Store configuration for cross-session memory
    store_type: str = Field("postgres", description="Store backend type")
    store_namespace: str = Field("conversation_memory", description="Store namespace")
    
    # Conversation settings
    max_conversation_turns: int = Field(100, description="Maximum conversation turns")
    conversation_timeout_minutes: int = Field(60, description="Conversation timeout")
    enable_conversation_persistence: bool = Field(True, description="Enable conversation persistence")
    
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
    secret_key: str = Field("dev-secret-key-change-in-production", description="Application secret key")
    
    # API
    api_host: str = Field("0.0.0.0", description="API host")
    api_port: int = Field(8000, description="API port")
    api_prefix: str = Field("/api/v1", description="API prefix")
    cors_origins: List[str] = Field(
        default=["http://localhost:3000"],
        description="CORS allowed origins"
    )
    
    @validator("cors_origins", pre=True)
    def parse_cors_origins(cls, v):
        """Parse CORS origins from comma-separated string or list."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v
    
    # Nested settings
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    qdrant: QdrantSettings = Field(default_factory=QdrantSettings)
    openai: OpenAISettings = Field(default_factory=OpenAISettings)
    local_llm: LocalLLMSettings = Field(default_factory=LocalLLMSettings)
    langgraph: LangGraphSettings = Field(default_factory=LangGraphSettings)
    processing: ProcessingSettings = Field(default_factory=ProcessingSettings)
    scraping: ScrapingSettings = Field(default_factory=ScrapingSettings)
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