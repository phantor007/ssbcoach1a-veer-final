# SSB Coach 1A Backend - Production Dockerfile
# Multi-stage build for optimal Python FastAPI deployment

# Stage 1: Base Python image
FROM python:3.11-slim AS base

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONHASHSEED=random \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    gcc \
    g++ \
    make \
    libffi-dev \
    libssl-dev \
    libcurl4-openssl-dev \
    libpq-dev \
    tzdata \
    && ln -sf /usr/share/zoneinfo/Asia/Kolkata /etc/localtime \
    && echo "Asia/Kolkata" > /etc/timezone \
    && rm -rf /var/lib/apt/lists/*

# Create app directory
WORKDIR /app

# Create non-root user for security
RUN useradd --create-home --shell /bin/bash --user-group ssbcoach1a

# Stage 2: Dependencies installation
FROM base AS deps

# Upgrade pip and install build tools
RUN pip install --upgrade pip setuptools wheel

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Stage 3: Production image
FROM base AS production

# Set production environment
ENV ENVIRONMENT=production \
    HOST=0.0.0.0 \
    PORT=8000 \
    WORKERS=4

# Create necessary directories
RUN mkdir -p /app/logs /app/uploads /app/tmp && \
    chown -R ssbcoach1a:ssbcoach1a /app

# Copy installed packages from deps stage
COPY --from=deps /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=deps /usr/local/bin /usr/local/bin

# Copy application code
COPY --chown=ssbcoach1a:ssbcoach1a . .

# Remove development files
RUN rm -rf \
    /app/Dockerfile* \
    /app/.dockerignore \
    /app/.git* \
    /app/README.md \
    /app/docs \
    /app/test* \
    /app/spec \
    /app/*.test.py \
    /app/*.spec.py \
    /app/pytest.ini \
    /app/.pytest_cache

# Set file permissions
RUN chmod +x /app/entrypoint.sh 2>/dev/null || echo "No entrypoint.sh found"

# Switch to non-root user
USER ssbcoach1a

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Expose port
EXPOSE 8000

# Start application with Gunicorn
CMD ["gunicorn", "main:app", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--workers", "4", \
     "--bind", "0.0.0.0:8000", \
     "--timeout", "120", \
     "--keep-alive", "5", \
     "--max-requests", "1000", \
     "--max-requests-jitter", "100", \
     "--access-logfile", "/app/logs/access.log", \
     "--error-logfile", "/app/logs/error.log", \
     "--log-level", "info"]