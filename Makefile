# Resume AI Development Makefile
.PHONY: help dev prod setup test clean build lint format check deps migration

# Default target
help:
	@echo "Resume AI Development Commands:"
	@echo ""
	@echo "Development:"
	@echo "  make dev            - Start full development environment"
	@echo "  make dev-api-only   - Start API only (for external services)"
	@echo "  make setup          - Initial development setup"
	@echo "  make test           - Run tests"
	@echo "  make lint           - Run linting"
	@echo "  make format         - Format code"
	@echo "  make check          - Run all checks (lint + test)"
	@echo ""
	@echo "Database:"
	@echo "  make migration - Create new migration"
	@echo "  make migrate   - Run migrations"
	@echo "  make rollback  - Rollback last migration"
	@echo ""
	@echo "Docker:"
	@echo "  make build     - Build Docker images"
	@echo "  make up        - Start services"
	@echo "  make down      - Stop services"
	@echo "  make logs      - View logs"
	@echo "  make shell     - Open shell in API container"
	@echo ""
	@echo "Production:"
	@echo "  make prod      - Start production environment"
	@echo "  make clean     - Clean up everything"

# Development environment
dev: up migrate
	@echo "✅ Development environment ready!"
	@echo "API: http://localhost:8000"
	@echo "Docs: http://localhost:8000/docs"

# API-only development (for external services)
dev-api-only:
	@echo "🚀 Starting API-only development environment..."
	@echo "Make sure your external services are running:"
	@echo "  - PostgreSQL"
	@echo "  - Redis" 
	@echo "  - Qdrant"
	@echo "  - MinIO/S3"
	@echo ""
	docker-compose -f docker-compose.api-only.yml up --build
	@echo "✅ API-only environment ready!"
	@echo "API: http://localhost:8000"
	@echo "Docs: http://localhost:8000/docs"

setup:
	@chmod +x scripts/dev-setup.sh
	@./scripts/dev-setup.sh

# Docker commands
build:
	docker-compose build

up:
	docker-compose up -d

down:
	docker-compose down

logs:
	docker-compose logs -f

shell:
	docker-compose exec api bash

# Production
prod:
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# Database
migration:
	@read -p "Migration name: " name; \
	docker-compose exec api python -m resume_ai.cli create-migration "$$name"

migrate:
	docker-compose exec api python -m resume_ai.cli migrate

rollback:
	docker-compose exec api python -m resume_ai.cli rollback

# Code quality
test:
	docker-compose exec api python -m pytest tests/ -v

lint:
	docker-compose exec api python -m flake8 src/
	docker-compose exec api python -m mypy src/

format:
	docker-compose exec api python -m black src/ tests/
	docker-compose exec api python -m isort src/ tests/

check: lint test
	@echo "✅ All checks passed!"

# Dependency management
deps:
	pip-compile pyproject.toml --extra dev -o requirements-dev.txt

# Clean up
clean:
	@chmod +x scripts/cleanup.sh
	@./scripts/cleanup.sh

# Health check
health:
	docker-compose exec api python -m resume_ai.cli check-health

# Install pre-commit hooks
install-hooks:
	pre-commit install

# Quick restart of API service
restart-api:
	docker-compose restart api

# View specific service logs
logs-api:
	docker-compose logs -f api

logs-db:
	docker-compose logs -f postgres

logs-redis:
	docker-compose logs -f redis

logs-qdrant:
	docker-compose logs -f qdrant

logs-minio:
	docker-compose logs -f minio