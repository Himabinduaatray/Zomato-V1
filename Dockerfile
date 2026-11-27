# FastAPI backend for Railway. Frontend deploys separately on Vercel.
# Docs: docs/deployment-plan.md

FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    APP_HOST=0.0.0.0 \
    PROCESSED_DATA_PATH=data/processed/restaurants.parquet

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-prod.txt .
RUN pip install --upgrade pip && pip install -r requirements-prod.txt

COPY src ./src
COPY data/processed/restaurants.parquet ./data/processed/restaurants.parquet
COPY pyproject.toml .

# Railway sets PORT; default 8000 for local docker runs.
CMD ["sh", "-c", "echo Starting on PORT=${PORT:-8000} && exec python -m uvicorn src.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
