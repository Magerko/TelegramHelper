FROM python:3.12-slim

# ffmpeg нужен для голосовых/audio (faster-whisper умеет webm/ogg через ffmpeg)
# libgomp1 — рантайм OpenMP для ctranslate2 (внутри faster-whisper)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       ffmpeg \
       libgomp1 \
       ca-certificates \
       tzdata \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    XDG_CACHE_HOME=/app/data/cache \
    HF_HOME=/app/data/cache/huggingface

# uid 10001 for the optional unprivileged mode (APP_UID/APP_GID in .env); the default stays root,
# so that ./data written by older root containers keeps working
RUN groupadd --gid 10001 app && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin app

WORKDIR /app

COPY requirements.txt ./
RUN pip install --upgrade pip \
    && pip install -r requirements.txt

COPY src/ ./src/
COPY main.py ./

# data — монтируется томом снаружи (БД, сессии, qdrant, media, кэш моделей)
RUN mkdir -p /app/data && chown -R app:app /app/data

CMD ["python", "main.py"]
