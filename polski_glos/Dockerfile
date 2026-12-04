ARG BUILD_FROM=python:3.12-slim-bookworm
FROM ${BUILD_FROM}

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
