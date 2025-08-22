# Resume AI Development Makefile
.PHONY: help dev prod setup test clean build lint format check deps

# Default target
help:
	@echo "Resume AI Development Commands:"
	@echo ""
	@echo "Environment:"
	@echo "  make dev            - Start development environment"
	@echo "  make prod           - Start production environment"
	@echo "  make tools          - Start with database admin tools"
	@echo ""
	@echo "Development:"
	@echo "  make setup          - Initial development setup"
	@echo "  make test           - Run tests"
	@echo "  make lint           - Run linting"
	@echo "  make format         - Format code"
	@echo "  make check          - Run all checks (lint + test)"
	@echo ""
	@echo "Database:"
	@echo "  make init-db        - Initialize database with auto-created tables"
	@echo ""
	@echo "Docker:"
	@echo "  make build          - Build Docker images"
	@echo "  make up             - Start services"
	@echo "  make down           - Stop services"
	@echo "  make logs           - View logs"
	@echo "  make shell          - Open shell in API container"
	@echo "  make clean          - Clean up everything"

# Development environment (auto-initializes database)
dev:
	@echo "🚀 Starting development environment..."
	DEBUG=true AUTO_INIT_DB=true docker-compose up -d
	@echo "✅ Development environment ready!"
	@echo "📊 Database tables auto-initialized"
	@echo "🌐 API: http://localhost:8000"
	@echo "📖 Docs: http://localhost:8000/docs"

# Production environment
prod:
	@echo "🚀 Starting production environment..."
	DEBUG=false BUILD_TARGET=production AUTO_INIT_DB=false docker-compose up -d
	@echo "✅ Production environment ready!"
	@echo "⚠️  Remember to manually initialize database in production"
	@echo "🌐 API: http://localhost:8000"

# Development with admin tools
tools:
	@echo "🚀 Starting development environment with admin tools..."
	DEBUG=true AUTO_INIT_DB=true docker-compose --profile tools up -d
	@echo "✅ Development environment with tools ready!"
	@echo "🌐 API: http://localhost:8000"
	@echo "📖 Docs: http://localhost:8000/docs"
	@echo "🛠️  Adminer: http://localhost:8080"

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



# Database
init-db:
	docker-compose exec api python -m resume_ai.cli init-db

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

