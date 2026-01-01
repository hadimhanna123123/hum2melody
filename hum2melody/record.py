"""Audio recording from microphone."""

import numpy as np
import sounddevice as sd


def record_audio(seconds: float, sr: int = 16000) -> np.ndarray:
    """
    Record audio from the default microphone.
    
    Args:
        seconds: Duration to record in seconds
        sr: Sample rate in Hz (default 16000 for CREPE)
    
    Returns:
        Mono audio as float32 numpy array in range [-1, 1]
    
    Raises:
        RuntimeError: If recording fails
    """
    try:
        print("Recording...")
        # Record mono audio
        audio = sd.rec(
            int(seconds * sr),
            samplerate=sr,
            channels=1,
            dtype='float32'
        )
        sd.wait()  # Wait until recording is finished
        
        # Flatten to 1D and apply DC removal
        audio = audio.flatten()
        audio = audio - np.mean(audio)
        
        return audio
        
    except Exception as e:
        raise RuntimeError(f"Failed to record audio: {e}")
