# syntax=docker/dockerfile:1
# Build from the repository root:  docker build -f backend/Dockerfile .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# CPU-only PyTorch first: it is the biggest layer and changes least often.
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu

# The shared ML package (model, tokenizer, features) and the API's dependencies.
COPY ml/pyproject.toml ml/pyproject.toml
COPY ml/speechforge_ml ml/speechforge_ml
COPY backend/pyproject.toml backend/pyproject.toml
COPY backend/app backend/app
RUN pip install ./ml ./backend

# Trained model and the app as run (alembic needs its ini + scripts).
COPY ml/artifacts/speechforge_net.pt ml/artifacts/vocab.json ml/artifacts/
COPY backend/alembic.ini backend/alembic.ini
COPY backend/alembic backend/alembic
COPY backend/docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh

RUN useradd --system --uid 10001 speechforge && chmod +x /usr/local/bin/docker-entrypoint.sh
USER speechforge

WORKDIR /app/backend
ENV MODEL_DIR=/app/ml/artifacts \
    ENVIRONMENT=prod \
    SCORER_THREADS=2
EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=3s --start-period=30s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=2).status == 200 else 1)"

ENTRYPOINT ["docker-entrypoint.sh"]
