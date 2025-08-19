# Multi-stage Dockerfile for Resume AI
FROM python:3.11-slim as base

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DISPLAY=:0 \
    QT_X11_NO_MITSHM=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    git \
    libpq-dev \
    tesseract-ocr \
    tesseract-ocr-eng \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libgthread-2.0-0 \
    libgtk-3-0 \
    && rm -rf /var/lib/apt/lists/*

# Create app user with home directory
RUN groupadd -r appuser && useradd -r -g appuser -m appuser

# Set work directory
WORKDIR /app

# Development stage
FROM base as development

# Install development dependencies
RUN pip install --upgrade pip

# Copy source code first (needed for pyproject.toml to find README.md)
COPY . .

# Change ownership to appuser before installing
RUN chown -R appuser:appuser /app

# Switch to app user before installing packages
USER appuser

# Add user bin to PATH
ENV PATH="/home/appuser/.local/bin:$PATH"

# Install Python dependencies as appuser
RUN pip install --user -e ".[dev]"

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Default command
CMD ["python", "-m", "resume_ai.main"]

# Production stage
FROM base as production

# Copy only necessary files
COPY pyproject.toml ./

# Create directories and change ownership first
RUN mkdir -p /app/data /app/logs && \
    chown -R appuser:appuser /app

# Switch to app user
USER appuser

# Add user bin to PATH
ENV PATH="/home/appuser/.local/bin:$PATH"

# Install production dependencies as appuser
RUN pip install --user --upgrade pip && \
    pip install --user .

# Copy source code
COPY --chown=appuser:appuser src/ ./src/
COPY --chown=appuser:appuser migrations/ ./migrations/
COPY --chown=appuser:appuser alembic.ini ./

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Production command
CMD ["python", "-m", "resume_ai.main"]