#!/bin/bash

# Development environment setup script
set -e

echo "🚀 Setting up Resume AI development environment..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker and try again."
    exit 1
fi

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file from .env.example..."
    cp .env.example .env
    echo "✅ .env file created. Please update it with your configuration."
fi

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p data logs uploads temp

# Build and start services
echo "🏗️  Building and starting services..."
docker-compose up -d --build

# Wait for services to be ready
echo "⏳ Waiting for services to start..."
sleep 30

# Check service health
echo "🔍 Checking service health..."
docker-compose ps

# Run database migrations
echo "📊 Running database migrations..."
docker-compose exec api python -m resume_ai.cli migrate

# Initialize vector database
echo "🔍 Initializing vector database..."
docker-compose exec api python -c "
import asyncio
from src.resume_ai.services.vector_store import initialize_vector_store
asyncio.run(initialize_vector_store())
"

echo "✅ Development environment setup complete!"
echo ""
echo "🌐 Services available at:"
echo "  - API: http://localhost:8000"
echo "  - API Docs: http://localhost:8000/docs"
echo "  - Database Admin: http://localhost:8080"
echo "  - Redis Commander: http://localhost:8081"
echo "  - MinIO Console: http://localhost:9001"
echo "  - Qdrant UI: http://localhost:6333/dashboard"
echo ""
echo "🔧 Useful commands:"
echo "  - View logs: docker-compose logs -f"
echo "  - Restart API: docker-compose restart api"
echo "  - Stop all: docker-compose down"
echo "  - Clean up: docker-compose down -v"