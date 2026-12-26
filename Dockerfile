FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DATA_DIR=/app/data \
    MODELS_DIR=/app/models

RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt backend/requirements.txt

# Install CPU-only PyTorch wheels first to keep the image smaller
RUN pip install --index-url https://download.pytorch.org/whl/cpu torch torchvision \
    && pip install -r backend/requirements.txt

COPY backend/ backend/
COPY models/ models/
RUN mkdir -p /app/data && chmod 777 /app/data

EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port ${PORT:-8000}"]
