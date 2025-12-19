import os
import logging
from faster_whisper import WhisperModel
import numpy as np

logger = logging.getLogger(__name__)

class ASR:
    def __init__(self, model_size="base.en", device="cpu", compute_type="int8"):
        logger.info(f"Loading Whisper model: {model_size} on {device}")
        try:
            self.model = WhisperModel(model_size, device=device, compute_type=compute_type)
            logger.info("Whisper model loaded")
        except Exception as e:
            logger.error(f"Failed to load Whisper model: {e}")
            self.model = None

    def transcribe(self, audio: np.ndarray):
        if not self.model:
            return "ASR Model not loaded."
        
        # audio: float32 array
        # faster-whisper expects float32
        segments, info = self.model.transcribe(audio, beam_size=5)
        text = " ".join([segment.text for segment in segments]).strip()
        return text
