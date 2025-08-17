"""Command line interface for Resume AI."""

import asyncio
import sys
from typing import Optional

import typer
from alembic import command
from alembic.config import Config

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
def init_db(
    create_tables: bool = typer.Option(True, help="Create database tables"),
    run_migrations: bool = typer.Option(False, help="Run pending migrations")
):
    """Initialize the database."""
    setup_logging()
    
    async def _init_db():
        try:
            logger.info("Initializing database...")
            
            if run_migrations:
                logger.info("Running database migrations...")
                alembic_cfg = Config("alembic.ini")
                command.upgrade(alembic_cfg, "head")
                logger.info("Migrations completed")
            
            if create_tables:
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
            
            # TODO: Check other services (Redis, Qdrant, S3)
            
        except Exception as e:
            logger.error("Health check failed", error=str(e), exc_info=True)
            typer.echo(f"❌ Health check failed: {e}")
            sys.exit(1)
        finally:
            await cleanup_database()
    
    asyncio.run(_check_health())


@app.command()
def create_migration(
    message: str = typer.Argument(..., help="Migration message"),
    autogenerate: bool = typer.Option(True, help="Auto-generate migration from model changes")
):
    """Create a new database migration."""
    setup_logging()
    
    try:
        logger.info("Creating migration", message=message)
        alembic_cfg = Config("alembic.ini")
        
        if autogenerate:
            command.revision(alembic_cfg, message=message, autogenerate=True)
        else:
            command.revision(alembic_cfg, message=message)
        
        typer.echo(f"✅ Migration created: {message}")
        
    except Exception as e:
        logger.error("Migration creation failed", error=str(e), exc_info=True)
        typer.echo(f"❌ Migration creation failed: {e}")
        sys.exit(1)


@app.command()
def migrate(
    revision: str = typer.Option("head", help="Target revision")
):
    """Run database migrations."""
    setup_logging()
    
    try:
        logger.info("Running migrations", target=revision)
        alembic_cfg = Config("alembic.ini")
        command.upgrade(alembic_cfg, revision)
        typer.echo("✅ Migrations completed")
        
    except Exception as e:
        logger.error("Migration failed", error=str(e), exc_info=True)
        typer.echo(f"❌ Migration failed: {e}")
        sys.exit(1)


@app.command()
def rollback(
    revision: str = typer.Option("-1", help="Target revision (default: previous)")
):
    """Rollback database migrations."""
    setup_logging()
    
    try:
        logger.info("Rolling back migrations", target=revision)
        alembic_cfg = Config("alembic.ini")
        command.downgrade(alembic_cfg, revision)
        typer.echo("✅ Rollback completed")
        
    except Exception as e:
        logger.error("Rollback failed", error=str(e), exc_info=True)
        typer.echo(f"❌ Rollback failed: {e}")
        sys.exit(1)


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
    typer.echo(f"Redis URL: {settings.redis.url}")
    typer.echo(f"Qdrant URL: {settings.qdrant.url}")
    typer.echo(f"S3 Bucket: {settings.s3.bucket_name}")


if __name__ == "__main__":
    app()