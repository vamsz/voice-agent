import logging
import numpy as np

logger = logging.getLogger(__name__)

class SileroVAD:
    """Voice Activity Detection using Silero VAD library."""
    
    def __init__(self, threshold: float = 0.5):
        self.threshold = threshold
        self.model = None
        self.torch = None
        
        logger.info("Loading Silero VAD model...")
        try:
            import torch
            self.torch = torch
            from silero_vad import load_silero_vad
            self.model = load_silero_vad()
            logger.info("Silero VAD model loaded successfully")
        except ImportError as e:
            logger.warning(f"Silero VAD import failed: {e}. Using simple energy-based VAD.")
        except Exception as e:
            logger.warning(f"Silero VAD load failed: {e}. Using simple energy-based VAD.")

    def reset(self):
        """Reset the model state."""
        if self.model is not None:
            try:
                self.model.reset_states()
            except:
                pass

    def process_chunk(self, audio_chunk: np.ndarray, sr: int = 16000) -> float:
        """
        Process an audio chunk and return speech probability.
        
        Args:
            audio_chunk: Float32 audio samples in [-1, 1]
            sr: Sample rate (must be 16000 for Silero)
            
        Returns:
            Speech probability between 0 and 1
        """
        if len(audio_chunk) == 0:
            return 0.0

        # If Silero model is available, use it
        if self.model is not None and self.torch is not None:
            try:
                audio_tensor = self.torch.from_numpy(audio_chunk).float()
                speech_prob = self.model(audio_tensor, sr).item()
                return speech_prob
            except Exception as e:
                logger.debug(f"Silero VAD error: {e}")
                # Fall through to energy-based VAD
        
        # Simple energy-based VAD as fallback
        energy = np.sqrt(np.mean(audio_chunk ** 2))
        # Threshold tuned for typical speech levels
        if energy > 0.02:
            return 0.8
        elif energy > 0.01:
            return 0.5
        else:
            return 0.1
