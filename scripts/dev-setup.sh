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

# Initialize database
echo "📊 Initializing database with auto-created tables..."
docker-compose exec api python -m resume_ai.cli init-db

# Test v1.2 functionality
echo "🧪 Testing v1.2 components..."
docker-compose exec api python test_v12_simple.py

echo "✅ Development environment setup complete!"
echo ""
echo "🌐 Services available at:"
echo "  - API: http://localhost:8000"
echo "  - API Docs: http://localhost:8000/docs"
echo "  - Database Admin: http://localhost:8080"
echo ""
echo "🔧 Useful commands:"
echo "  - View logs: docker-compose logs -f"
echo "  - Restart API: docker-compose restart api"
echo "  - Stop all: docker-compose down"
echo "  - Clean up: docker-compose down -v"