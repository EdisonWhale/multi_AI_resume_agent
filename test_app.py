#!/usr/bin/env python3
"""Simple test application for Resume AI."""

from fastapi import FastAPI
from fastapi.responses import JSONResponse
import uvicorn
import os

# Create FastAPI app
app = FastAPI(
    title="Resume AI Test",
    description="Simple test application for Resume AI backend",
    version="0.1.0"
)

@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "Resume AI Backend is running!"}

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Resume AI Test",
        "version": "0.1.0",
        "python_version": os.sys.version.split()[0],
        "environment": os.getenv("ENVIRONMENT", "development")
    }

@app.get("/api/v1/status")
async def api_status():
    """API status endpoint."""
    return {
        "api_status": "operational",
        "endpoints": [
            "GET / - Root endpoint",
            "GET /health - Health check", 
            "GET /docs - API documentation",
            "GET /api/v1/status - API status"
        ],
        "next_steps": [
            "Configure database connection",
            "Set up OpenAI API integration",
            "Enable workflow agents",
            "Add file upload endpoints"
        ]
    }

if __name__ == "__main__":
    uvicorn.run(
        "test_app:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )