"""Transcribe pitch contour to MIDI notes using change-point detection."""

import numpy as np
from scipy.signal import medfilt
from scipy.ndimage import median_filter
from typing import List, Tuple

# Default constants (can be overridden via function parameters)
DEFAULT_VOICING_THRESHOLD = 0.8
DEFAULT_MIN_NOTE_SECONDS = 0.02
DEFAULT_STEP_SIZE_MS = 5
DEFAULT_PITCH_CHANGE_THRESHOLD = 0.8
DEFAULT_SMOOTHING_KERNEL = 3


def hz_to_midi(f_hz: np.ndarray) -> np.ndarray:
    """Convert frequency in Hz to MIDI note number (float)."""
    with np.errstate(divide='ignore', invalid='ignore'):
        result = 69 + 12 * np.log2(f_hz / 440.0)
        result = np.where(f_hz > 0, result, 0)
    return result


def find_note_boundaries(midi_smooth: np.ndarray, voiced: np.ndarray, pitch_change_threshold: float) -> List[int]:
    """
    Find indices where notes change using derivative-based segmentation.
    
    Detects significant pitch jumps in the smoothed contour.
    """
    boundaries = [0]  # Start with first frame
    
    # Calculate pitch differences
    pitch_diff = np.abs(np.diff(midi_smooth))
    
    for i in range(1, len(midi_smooth)):
        if not voiced[i]:
            # Unvoiced frame - potential boundary
            if voiced[i-1]:  # Was voiced, now unvoiced
                boundaries.append(i)
        elif not voiced[i-1]:
            # Just became voiced - start of new segment
            boundaries.append(i)
        elif pitch_diff[i-1] > pitch_change_threshold:
            # Significant pitch jump - new note
            boundaries.append(i)
    
    boundaries.append(len(midi_smooth))  # End boundary
    return sorted(set(boundaries))


def contour_to_notes(
    time: np.ndarray,
    frequency: np.ndarray,
    confidence: np.ndarray,
    voicing_threshold: float = DEFAULT_VOICING_THRESHOLD,
    min_note_seconds: float = DEFAULT_MIN_NOTE_SECONDS,
    pitch_change_threshold: float = DEFAULT_PITCH_CHANGE_THRESHOLD,
    smoothing_kernel: int = DEFAULT_SMOOTHING_KERNEL,
    step_size_ms: int = DEFAULT_STEP_SIZE_MS,
    outlier_threshold: int = 10,
) -> List[Tuple[float, float, int]]:
    """
    Convert pitch contour to discrete MIDI notes using change-point detection.
    
    Algorithm:
    1. Smooth the pitch contour with median filter
    2. Detect boundaries where pitch changes significantly
    3. For each segment, use median pitch (robust to outliers)
    4. Merge adjacent segments with same quantized pitch
    5. Remove outlier notes (octave errors)
    
    Args:
        time: Timestamps in seconds for each frame
        frequency: Pitch in Hz for each frame  
        confidence: Voicing confidence 0-1 for each frame
        voicing_threshold: Confidence threshold for voiced frames (0-1)
        min_note_seconds: Minimum note duration in seconds
        pitch_change_threshold: Semitones jump to trigger new note
        smoothing_kernel: Median filter kernel size (must be odd)
        step_size_ms: Frame step size in milliseconds
        outlier_threshold: Semitones - notes jumping this far from BOTH neighbors are removed
    
    Returns:
        List of (start_time, end_time, midi_pitch) tuples
    """
    # Ensure kernel is odd
    if smoothing_kernel % 2 == 0:
        smoothing_kernel += 1
    
    hop = step_size_ms / 1000.0
    n = len(time)
    
    if n == 0:
        return []
    
    voiced = confidence >= voicing_threshold
    
    # Convert to MIDI
    midi_float = hz_to_midi(frequency)
    midi_float[~voiced] = 0
    
    # Smooth pitch contour to reduce jitter (but preserve jumps)
    midi_smooth = midi_float.copy()
    if np.sum(voiced) > smoothing_kernel:
        # Only smooth voiced regions
        voiced_indices = np.where(voiced)[0]
        if len(voiced_indices) > smoothing_kernel:
            voiced_pitches = midi_float[voiced]
            smoothed = medfilt(voiced_pitches, kernel_size=smoothing_kernel)
            midi_smooth[voiced] = smoothed
    
    # Find note boundaries
    boundaries = find_note_boundaries(midi_smooth, voiced, pitch_change_threshold)
    
    # Extract notes from segments
    raw_notes: List[Tuple[float, float, int]] = []
    
    for i in range(len(boundaries) - 1):
        start_idx = boundaries[i]
        end_idx = boundaries[i + 1] - 1
        
        if end_idx < start_idx:
            continue
            
        # Get segment
        segment_voiced = voiced[start_idx:end_idx + 1]
        segment_midi = midi_smooth[start_idx:end_idx + 1]
        
        # Skip if mostly unvoiced
        if np.sum(segment_voiced) < 2:
            continue
        
        # Get voiced pitches in this segment
        voiced_pitches = segment_midi[segment_voiced]
        
        if len(voiced_pitches) == 0:
            continue
        
        # Use MEDIAN pitch (robust to outliers/slides)
        median_pitch = np.median(voiced_pitches)
        quantized_pitch = int(np.round(median_pitch))
        
        # Calculate timing
        start_t = float(time[start_idx])
        end_t = float(time[min(end_idx, n-1)] + hop)
        duration = end_t - start_t
        
        if duration >= min_note_seconds and quantized_pitch > 0:
            raw_notes.append((start_t, end_t, quantized_pitch))
    
    # Merge consecutive notes with same pitch
    if not raw_notes:
        return []
    
    merged: List[Tuple[float, float, int]] = [raw_notes[0]]
    
    for (s, e, p) in raw_notes[1:]:
        prev_s, prev_e, prev_p = merged[-1]
        
        # Merge if same pitch and close together (within 50ms gap)
        if p == prev_p and (s - prev_e) < 0.05:
            merged[-1] = (prev_s, e, prev_p)
        else:
            merged.append((s, e, p))
    
    # Remove outlier notes (likely octave errors)
    # A note is an outlier if it's very different from its neighbors
    filtered = remove_outlier_notes(merged, max_jump=outlier_threshold)
    
    return filtered


def remove_outlier_notes(notes: List[Tuple[float, float, int]], 
                          max_jump: int = 10,
                          min_duration_for_jump: float = 0.05) -> List[Tuple[float, float, int]]:
    """
    Remove notes that are likely octave errors or noise spikes.
    
    A note is considered an outlier if:
    - It jumps more than max_jump semitones from BOTH neighbors
    - AND it's shorter than the surrounding notes
    
    This preserves legitimate fast passages while removing artifacts.
    
    Args:
        notes: List of (start, end, pitch) tuples
        max_jump: Maximum semitone jump before considering as potential outlier
        min_duration_for_jump: Very short notes with big jumps are suspicious
    """
    if len(notes) <= 2:
        return notes
    
    filtered = []
    
    for i, (s, e, p) in enumerate(notes):
        duration = e - s
        
        # First and last notes - keep if not extremely short
        if i == 0:
            if len(notes) > 1:
                next_p = notes[1][2]
                # Keep if reasonable jump or decent duration
                if abs(p - next_p) <= max_jump or duration > min_duration_for_jump:
                    filtered.append((s, e, p))
            else:
                filtered.append((s, e, p))
            continue
            
        if i == len(notes) - 1:
            prev_p = notes[i-1][2]
            if abs(p - prev_p) <= max_jump or duration > min_duration_for_jump:
                filtered.append((s, e, p))
            continue
        
        # Middle notes - check both neighbors
        prev_p = notes[i-1][2]
        next_p = notes[i+1][2]
        
        jump_from_prev = abs(p - prev_p)
        jump_to_next = abs(p - next_p)
        
        # It's an outlier if it jumps far from BOTH neighbors
        # (a real note change would be close to at least one neighbor)
        is_outlier = (jump_from_prev > max_jump and jump_to_next > max_jump)
        
        # But keep it if it's long enough (real sustained note)
        if is_outlier and duration < min_duration_for_jump * 2:
            # Skip this note - it's likely an artifact
            continue
        
        filtered.append((s, e, p))
    
    return filtered
