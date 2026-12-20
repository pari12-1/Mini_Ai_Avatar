FROM node:22-bookworm-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    AVATAR_DATA_DIR=/app/data \
    AVATAR_SECURE_COOKIE=1 \
    HF_HUB_DISABLE_XET=1 \
    HF_HUB_DISABLE_TELEMETRY=1 \
    OMP_NUM_THREADS=2

WORKDIR /app
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 1000 --user-group --create-home app \
    && install -d -o app -g app /app/data

COPY requirement.txt ./
RUN python -m pip install --no-cache-dir -r requirement.txt

COPY backend/ ./backend/
COPY --from=frontend /app/frontend/dist/ ./frontend/dist/

USER app
RUN python -c "from faster_whisper.utils import download_model; download_model('base.en')" \
    && python -c "from chromadb.utils.embedding_functions import DefaultEmbeddingFunction; DefaultEmbeddingFunction()(['warmup'])" \
    && PYTHONPATH=backend python -c "from services.emotion_service import load_emotion_model; load_emotion_model()"

EXPOSE 8000
CMD ["sh", "-c", "exec python -m uvicorn main:app --app-dir backend --host 0.0.0.0 --port \"${PORT:-8000}\""]
