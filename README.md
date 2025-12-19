# Real-Time Speech-to-Action Voice Agent

A production-grade voice agent that listens, transcribes, understands intent, and executes actions using free LLMs (Groq/OpenRouter).

## Features
- **Real-time VAD**: Silero VAD for robust speech detection.
- **Local ASR**: Faster-Whisper (runs on CPU).
- **Free LLMs**: Groq (Llama3) or OpenRouter fallback.
- **Safety Policy**: Intent whitelisting and user confirmation.
- **Observability**: Latency and token usage metrics.

## Quick Start (Local)

1. **Prerequisites**
   - Python 3.11+
   - Microphone

2. **Setup**
   ```bash
   # Install dependencies
   pip install -r requirements.txt
   ```

3. **Environment**
   Create a `.env` file (or set env vars):
   ```
   GROQ_API_KEY=gsk_...
   OPENROUTER_API_KEY=sk-or-...
   ```

4. **Run**
   ```bash
   uvicorn app.main:app --reload
   ```
   Open [http://localhost:8000](http://localhost:8000).

5. **Demo Script**
   - Click "Start Mic".
   - Say: *"Draft an email to bob@example.com about the meeting."*
   - Watch the **Live Transcript** and **Action Preview**.
   - Review the metrics (Latency, Tokens).
   - Click "Confirm Action" to execute (mock).

## Evaluation
- **Latency**: Check the "System Logs" panel in the UI. It reports `ASR`, `LLM`, and `Total` latency per request.
- **Tool Success**: Verify "Action Preview" matches your intent.

## Deployment (Docker)

1. **Build**
   ```bash
   docker build -t voice-agent .
   ```

2. **Run**
   ```bash
   docker run -p 8000:8000 -e GROQ_API_KEY=... -e OPENROUTER_API_KEY=... voice-agent
   ```
