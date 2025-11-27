# Multi-stage build for Python backend
FROM python:3.12-slim AS builder

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

# Set working directory
WORKDIR /app

# Copy Python project files
COPY pyproject.toml uv.lock ./

# Install dependencies
RUN uv sync --frozen --no-cache

# Production stage
FROM python:3.12-slim AS production

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

# Create app user and necessary directories
RUN groupadd -g 1001 python && \
    useradd -r -u 1001 -g python -m -d /home/backend backend && \
    mkdir -p /home/backend/.cache/uv && \
    chown -R backend:python /home/backend

# Set working directory
WORKDIR /app

# Copy Python project files
COPY pyproject.toml uv.lock ./

# Install production dependencies
RUN uv sync --frozen --no-cache --no-dev

# Copy source code
COPY . .

# Copy additional files
COPY docker-entrypoint.sh /docker-entrypoint.sh
RUN chmod +x /docker-entrypoint.sh

# Set environment variables for uv
ENV UV_CACHE_DIR=/home/backend/.cache/uv
ENV UV_PROJECT_ENVIRONMENT=/app/.venv

# Create necessary directories and set permissions
RUN mkdir -p /app/logs && \
    touch /app/logs/app.log && \
    chmod 644 /app/logs/app.log && \
    chown -R backend:python /app

USER backend

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/api/v1/health || exit 1

# Start the application
ENTRYPOINT ["/docker-entrypoint.sh"]
CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]