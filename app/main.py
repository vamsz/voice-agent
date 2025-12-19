import os
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
import logging
import numpy as np
import time
from app.vad import SileroVAD
from app.asr import ASR
from app.intent import IntentExtractor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

from app.policy import PolicyEngine
from app.tools import ToolManager

# Initialize ASR globally
asr_model = ASR(model_size=os.getenv("WHISPER_MODEL", "base.en"))
intent_extractor = IntentExtractor()
policy_engine = PolicyEngine()
tool_manager = ToolManager()

app = FastAPI(title="Real-Time Speech-to-Action Voice Agent")

# Mount static files
static_path = Path(__file__).parent / "static"
static_path.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_path)), name="static")

@app.get("/")
async def get():
    return FileResponse(static_path / "index.html")

@app.websocket("/ws/audio")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    logger.info("WebSocket connection accepted")
    
    vad = SileroVAD()
    buffer = bytearray()
    # 512 samples @ 16kHz = 32ms. 2 bytes per sample -> 1024 bytes.
    # We'll use 512 samples for VAD granularity.
    CHUNK_SIZE_SAMPLES = 512
    CHUNK_SIZE_BYTES = CHUNK_SIZE_SAMPLES * 2 
    
    speech_active = False
    speech_frames = []
    silence_frames = 0
    SILENCE_THRESHOLD = 20 # ~600ms of silence to stop

    try:
        while True:
            # Receive generic message to handle both Audio and JSON commands
            message = await websocket.receive()
            
            if message["type"] == "websocket.disconnect":
                logger.info("WebSocket disconnected")
                break
            
            if message["type"] == "websocket.receive":
                if "bytes" in message and message["bytes"]:
                    data = message["bytes"]
                    buffer.extend(data)
                    
                    while len(buffer) >= CHUNK_SIZE_BYTES:
                        chunk_bytes = buffer[:CHUNK_SIZE_BYTES]
                        buffer = buffer[CHUNK_SIZE_BYTES:]
                        
                        # Convert bytes to float32
                        audio_int16 = np.frombuffer(chunk_bytes, dtype=np.int16)
                        audio_float32 = audio_int16.astype(np.float32) / 32768.0
                        
                        prob = vad.process_chunk(audio_float32)
                        
                        if prob > 0.5:
                            speech_active = True
                            silence_frames = 0
                            speech_frames.append(audio_int16)
                        else:
                            if speech_active:
                                silence_frames += 1
                                speech_frames.append(audio_int16)
                                
                                if silence_frames > SILENCE_THRESHOLD:
                                    logger.info("End of speech detected")
                                    full_audio_int16 = np.concatenate(speech_frames)
                                    # Convert int16 to float32 for ASR
                                    full_audio = full_audio_int16.astype(np.float32) / 32768.0
                                    
                                    # Measure pipeline
                                    start_time = time.time()
                                    
                                    logger.info(f"Transcribing {len(full_audio)} samples...")
                                    asr_start = time.time()
                                    transcript = asr_model.transcribe(full_audio)
                                    asr_latency = time.time() - asr_start
                                    logger.info(f"Transcript: {transcript} (ASR: {asr_latency:.2f}s)")
                                    
                                    await websocket.send_json({
                                        "status": "transcript", 
                                        "text": transcript,
                                        "is_final": True
                                    })
                                    
                                    if transcript:
                                        logger.info("Extracting intent...")
                                        intent_resp = intent_extractor.extract(transcript)
                                        intent_data = intent_resp.get("content", {})
                                        llm_metadata = intent_resp.get("metadata", {})
                                        
                                        logger.info(f"Intent: {intent_data}")
                                        
                                        policy_result = policy_engine.check(intent_data)
                                        
                                        total_latency = time.time() - start_time
                                        metrics = {
                                            "asr_latency": round(asr_latency, 3),
                                            "llm_latency": round(llm_metadata.get("latency", 0), 3),
                                            "total_latency": round(total_latency, 3),
                                            "tokens": llm_metadata.get("usage", {}),
                                            "provider": llm_metadata.get("provider", "unknown")
                                        }

                                        if not policy_result["allowed"]:
                                             await websocket.send_json({
                                                "status": "error",
                                                "message": f"Policy Violation: {policy_result['reason']}",
                                                "metrics": metrics
                                            })
                                        else:
                                            await websocket.send_json({
                                                "status": "intent",
                                                "data": intent_data,
                                                "policy": policy_result,
                                                "metrics": metrics
                                            })
                                    
                                    speech_active = False
                                    speech_frames = []
                                    silence_frames = 0
                                    vad.reset()

                if "text" in message and message["text"]:
                    try:
                        text_data = json.loads(message["text"])
                        if text_data.get("action") == "confirm":
                            # Execute the tool
                            # The frontend sends back the intent data to confirm (or we statefully store it)
                            # Stateless is easier: frontend sends {action: confirm, data: ...}
                            intent_to_execute = text_data.get("data")
                            if intent_to_execute:
                                logger.info(f"Executing tool for intent: {intent_to_execute}")
                                result = tool_manager.execute(intent_to_execute)
                                await websocket.send_json({
                                    "status": "execution_result",
                                    "result": result
                                })
                    except Exception as e:
                        logger.error(f"Error processing text message: {e}")

    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
    except Exception as e:
        logger.error(f"Error in websocket: {e}")
        try:
            await websocket.close()
        except:
            pass
