# syntax=docker/dockerfile:1
FROM python:3.14-slim

# Install uv from the official image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

# Copy workspace manifests and shared package first for Docker layer caching
COPY pyproject.toml uv.lock ./
COPY shared ./shared
COPY services/auth-service/pyproject.toml services/auth-service/README.md ./services/auth-service/
COPY services/order-service/pyproject.toml ./services/order-service/
COPY services/product-service/pyproject.toml ./services/product-service/

# Install auth-service dependencies and the local shared workspace package
RUN uv sync --frozen --no-dev --package auth-service

# Copy auth-service application code
COPY services/auth-service/src ./services/auth-service/src

ENV PATH="/app/.venv/bin:$PATH"

WORKDIR /app/services/auth-service/src

EXPOSE 8000

# Runtime env vars (DATABASE_URL_AUTH, JWT_SECRET_KEY, JWT_EXPIRE_MINUTES, etc.)
# are injected via `docker run --env-file ...` or Compose `env_file:` — never baked into the image.
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
