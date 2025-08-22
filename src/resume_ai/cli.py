"""Command line interface for Resume AI."""

import asyncio
import sys
from typing import Optional

import typer

from .core.config import settings
from .core.logging import setup_logging, get_logger
from .services.database import initialize_database, cleanup_database, check_database_health

app = typer.Typer(help="Resume AI CLI")
logger = get_logger(__name__)


@app.command()
def main():
    """Run the main application."""
    from .main import main as run_main
    run_main()


@app.command()
def init_db():
    """Initialize the database with auto-created tables."""
    setup_logging()
    
    async def _init_db():
        try:
            logger.info("Initializing database...")
            await initialize_database()
            
            # Check health
            health = await check_database_health()
            if health["status"] == "healthy":
                logger.info("Database initialization completed successfully")
                typer.echo("✅ Database initialized successfully")
            else:
                logger.error("Database health check failed", health=health)
                typer.echo("❌ Database health check failed")
                sys.exit(1)
                
        except Exception as e:
            logger.error("Database initialization failed", error=str(e), exc_info=True)
            typer.echo(f"❌ Database initialization failed: {e}")
            sys.exit(1)
        finally:
            await cleanup_database()
    
    asyncio.run(_init_db())


@app.command()
def check_health():
    """Check application health."""
    setup_logging()
    
    async def _check_health():
        try:
            # Check database
            db_health = await check_database_health()
            typer.echo(f"Database: {db_health['status']}")
            
            if db_health["status"] == "healthy":
                typer.echo("  ✅ Connection: OK")
                typer.echo(f"  ⏱️  Response time: {db_health['response_time_ms']}ms")
                typer.echo(f"  🔗 Pool: {db_health['pool']}")
            else:
                typer.echo(f"  ❌ Error: {db_health.get('error', 'Unknown')}")
            
            # v1.2: PostgreSQL-only architecture, no external dependencies
            
        except Exception as e:
            logger.error("Health check failed", error=str(e), exc_info=True)
            typer.echo(f"❌ Health check failed: {e}")
            sys.exit(1)
        finally:
            await cleanup_database()
    
    asyncio.run(_check_health())





@app.command()
def show_config():
    """Show current configuration."""
    setup_logging()
    
    typer.echo("📊 Current Configuration:")
    typer.echo(f"App Name: {settings.app_name}")
    typer.echo(f"Version: {settings.app_version}")
    typer.echo(f"Debug: {settings.debug}")
    typer.echo(f"Log Level: {settings.log_level}")
    typer.echo(f"API Host: {settings.api_host}:{settings.api_port}")
    typer.echo(f"Database URL: {settings.database.url.split('@')[-1]}")  # Hide credentials
    typer.echo("Architecture: PostgreSQL-only (v1.2 compliant)")
    typer.echo("Note: Qdrant and Redis removed per v1.2 specification")


if __name__ == "__main__":
    app()