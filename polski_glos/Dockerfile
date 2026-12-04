# Bezpośredni obraz multi-arch (amd64 + aarch64) oparty na Debianie;
# nie używamy ARG BUILD_FROM, ponieważ nowszy Supervisor wstrzykuje
# domyslnie obraz Alpine (ghcr.io/home-assistant/base:latest).
FROM python:3.12-slim-bookworm

LABEL org.opencontainers.image.title="Polski Głos (Wyoming TTS/STT)" \
      org.opencontainers.image.description="Lokalny serwer Wyoming TTS (Wilga) i przyszły STT dla Home Assistant" \
      org.opencontainers.image.source="https://github.com/borewik/ha-polski-glos" \
      org.opencontainers.image.licenses="CC-BY-NC-4.0"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    XDG_CACHE_HOME=/data/cache \
    HF_HOME=/data/cache/huggingface \
    HF_HUB_CACHE=/data/cache/huggingface/hub

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/polski_glos

RUN pip install --no-cache-dir \
    "wilga>=0.3.0,<0.4.0" \
    "wyoming>=1.8.0,<2.0.0"

COPY app/ ./app/

EXPOSE 10200

CMD ["python3", "-m", "app.main"]
