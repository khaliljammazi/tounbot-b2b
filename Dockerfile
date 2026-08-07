FROM node:22-alpine AS frontend-build
WORKDIR /frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg curl chromium chromium-driver \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
# Install the CPU-only PyTorch wheel first. The default PyPI Linux wheel pulls
# multi-gigabyte CUDA libraries that are unusable on the target CPU-only VPS.
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu "torch>=2.2,<3" \
    && pip install --no-cache-dir -r requirements.txt

COPY . .
COPY --from=frontend-build /frontend/build /app/frontend/build
RUN chmod +x /app/docker-entrypoint.sh \
    && useradd --create-home --uid 10001 appuser \
    && mkdir -p /data /shared/voice \
    && chown -R appuser:appuser /app /data /shared/voice

USER appuser

EXPOSE 5000

ENTRYPOINT ["/app/docker-entrypoint.sh"]
