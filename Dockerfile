# Docker (not Render's native Python) so the bot keeps full features:
# ffmpeg = voice/audio transcription + TTS conversion,
# poppler-utils = PDF reading (pdftotext),
# fonts-noto-cjk = Chinese text in /q quote stickers.
FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ffmpeg poppler-utils fonts-noto-cjk ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

ENV PYTHONUNBUFFERED=1
# Render injects PORT; service.py webhook mode binds 0.0.0.0:$PORT
CMD ["python3", "service.py", "webhook"]
