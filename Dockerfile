FROM python:3.11-slim

WORKDIR /app

# Install system dependencies (portaudio/libsndfile might be needed for some audio libs, 
# but fast-whisper/silero usually handle it. git is useful.)
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Pre-download models to bake them into image (optional but good for speed)
# RUN python -c "from app.vad import SileroVAD; SileroVAD()"
# RUN python -c "from faster_whisper import WhisperModel; WhisperModel('base.en')"

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
