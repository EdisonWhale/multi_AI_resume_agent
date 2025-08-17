"""Main entry point for the Resume AI application."""

import uvicorn

from .api.app import app
from .core.config import settings


def main() -> None:
    """Run the application."""
    uvicorn.run(
        "resume_ai.api.app:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
        access_log=True,
    )


if __name__ == "__main__":
    main()