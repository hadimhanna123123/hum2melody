"""Pitch extraction using CREPE."""

import numpy as np
import crepe


def extract_pitch(
    audio: np.ndarray, 
    sr: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Extract pitch from audio using CREPE.
    
    Args:
        audio: Mono audio signal as float32
        sr: Sample rate in Hz
    
    Returns:
        Tuple of (time, frequency, confidence, activation) where:
        - time: timestamps in seconds (n_frames,)
        - frequency: pitch in Hz (n_frames,)
        - confidence: voicing confidence 0-1 (n_frames,)
        - activation: raw CREPE output (n_frames, 360)
    """
    time, frequency, confidence, activation = crepe.predict(
        audio,
        sr,
        viterbi=False,
        step_size=5
    )
    
    return time, frequency, confidence, activation
