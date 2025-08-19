"""Frontend configuration settings.

Centralized configuration management with environment variable support.
Designed for easy deployment and testing.
"""

import os
from functools import lru_cache
from typing import List, Optional
from pathlib import Path

from pydantic import BaseModel, Field, validator
from pydantic_settings import BaseSettings


class APISettings(BaseModel):
    """API connection settings."""
    
    base_url: str = Field(
        default="http://localhost:8000",
        description="Backend API base URL"
    )
    api_prefix: str = Field(
        default="/api/v1",
        description="API endpoint prefix"
    )
    timeout_seconds: int = Field(
        default=30,
        description="Request timeout in seconds"
    )
    max_retries: int = Field(
        default=3,
        description="Maximum retry attempts"
    )
    retry_delay: float = Field(
        default=1.0,
        description="Delay between retries in seconds"
    )

    @property
    def full_url(self) -> str:
        """Get full API URL."""
        return f"{self.base_url.rstrip('/')}{self.api_prefix}"


class UploadSettings(BaseModel):
    """File upload configuration."""
    
    max_file_size_mb: int = Field(
        default=10,
        description="Maximum file size in MB"
    )
    allowed_extensions: List[str] = Field(
        default_factory=lambda: ["pdf", "docx", "txt", "png", "jpg", "jpeg"],
        description="Allowed file extensions"
    )
    chunk_size: int = Field(
        default=8192,
        description="Upload chunk size in bytes"
    )

    @property
    def max_file_size_bytes(self) -> int:
        """Get maximum file size in bytes."""
        return self.max_file_size_mb * 1024 * 1024


class UISettings(BaseModel):
    """UI/UX configuration."""
    
    page_title: str = Field(
        default="Resume AI",
        description="Application page title"
    )
    page_icon: str = Field(
        default="📄",
        description="Page icon"
    )
    layout: str = Field(
        default="wide",
        description="Streamlit layout mode"
    )
    theme: str = Field(
        default="light",
        description="UI theme"
    )
    auto_refresh_interval: int = Field(
        default=5,
        description="Auto refresh interval in seconds"
    )
    sidebar_state: str = Field(
        default="expanded",
        description="Initial sidebar state"
    )


class SecuritySettings(BaseModel):
    """Security configuration."""
    
    enable_file_validation: bool = Field(
        default=True,
        description="Enable file type validation"
    )
    enable_size_validation: bool = Field(
        default=True,
        description="Enable file size validation"
    )
    enable_content_scan: bool = Field(
        default=True,
        description="Enable content security scanning"
    )
    session_timeout_minutes: int = Field(
        default=60,
        description="Session timeout in minutes"
    )


class CacheSettings(BaseModel):
    """Caching configuration."""
    
    enable_caching: bool = Field(
        default=True,
        description="Enable response caching"
    )
    cache_ttl_seconds: int = Field(
        default=300,
        description="Cache TTL in seconds"
    )
    max_cache_size: int = Field(
        default=100,
        description="Maximum cache entries"
    )


class LoggingSettings(BaseModel):
    """Logging configuration."""
    
    level: str = Field(
        default="INFO",
        description="Logging level"
    )
    format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log format"
    )
    enable_file_logging: bool = Field(
        default=False,
        description="Enable file logging"
    )
    log_file_path: Optional[str] = Field(
        default=None,
        description="Log file path"
    )

    @validator("level")
    def validate_level(cls, v: str) -> str:
        """Validate logging level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Log level must be one of {valid_levels}")
        return v.upper()


class Settings(BaseSettings):
    """Main application settings."""
    
    # Environment
    environment: str = Field(
        default="development",
        description="Application environment"
    )
    debug: bool = Field(
        default=True,
        description="Debug mode"
    )
    
    # Feature flags
    enable_analytics: bool = Field(
        default=False,
        description="Enable analytics tracking"
    )
    enable_error_reporting: bool = Field(
        default=False,
        description="Enable error reporting"
    )
    
    # Nested settings
    api: APISettings = Field(
        default_factory=APISettings,
        description="API settings"
    )
    upload: UploadSettings = Field(
        default_factory=UploadSettings,
        description="Upload settings"
    )
    ui: UISettings = Field(
        default_factory=UISettings,
        description="UI settings"
    )
    security: SecuritySettings = Field(
        default_factory=SecuritySettings,
        description="Security settings"
    )
    cache: CacheSettings = Field(
        default_factory=CacheSettings,
        description="Cache settings"
    )
    logging: LoggingSettings = Field(
        default_factory=LoggingSettings,
        description="Logging settings"
    )

    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        env_nested_delimiter = "__"
        case_sensitive = False
        extra = "ignore"

    @validator("environment")
    def validate_environment(cls, v: str) -> str:
        """Validate environment."""
        valid_envs = ["development", "staging", "production"]
        if v.lower() not in valid_envs:
            raise ValueError(f"Environment must be one of {valid_envs}")
        return v.lower()

    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.environment == "development"

    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return self.environment == "production"


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings.
    
    Returns:
        Settings: Application settings instance
    """
    return Settings()


# Global settings instance
settings = get_settings()