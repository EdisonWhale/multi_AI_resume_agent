#!/bin/bash

# Development environment cleanup script
set -e

echo "🧹 Cleaning up Resume AI development environment..."

# Stop all services
echo "🛑 Stopping services..."
docker-compose down

# Remove volumes (optional)
read -p "Remove all data volumes? This will delete all data! (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "🗑️  Removing volumes..."
    docker-compose down -v
    docker volume prune -f
fi

# Remove images (optional)
read -p "Remove Docker images? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "🗑️  Removing images..."
    docker-compose down --rmi all
    docker image prune -f
fi

# Clean up temporary files
echo "🧽 Cleaning temporary files..."
rm -rf temp/*
rm -rf logs/*
rm -rf data/temp/*

echo "✅ Cleanup complete!"