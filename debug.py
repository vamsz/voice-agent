import sys
print(f"Python version: {sys.version}")

print("Importing numpy...")
import numpy
print("Numpy imported.")

print("Importing onnxruntime...")
import onnxruntime
print("Onnxruntime imported.")

print("Importing faster_whisper...")
try:
    from faster_whisper import WhisperModel
    print("faster_whisper imported.")
except ImportError as e:
    print(f"Failed to import faster_whisper: {e}")
except Exception as e:
    print(f"Error importing faster_whisper: {e}")

print("Importing silero setup...")
try:
    from app.vad import SileroVAD
    print("SileroVAD class imported.")
except Exception as e:
    print(f"Failed to import SileroVAD: {e}")

print("Done.")
