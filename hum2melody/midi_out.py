"""MIDI export with instrument selection."""

import pretty_midi
from typing import List, Tuple


# Instrument name to General MIDI program number
INSTRUMENTS = {
    "Acoustic Grand Piano": 0,
    "Electric Piano 1": 4,
    "Acoustic Guitar (steel)": 25,
    "Violin": 40,
    "Cello": 42,
    "Trumpet": 56,
    "Flute": 73,
    "Synth Lead": 81,
}


def write_midi(
    notes: List[Tuple[float, float, int]],
    program: int,
    out_path: str
) -> None:
    """
    Write notes to a MIDI file with specified instrument.
    
    Args:
        notes: List of (start_time, end_time, midi_pitch) tuples
        program: General MIDI program number (0-127)
        out_path: Output file path
    """
    # Create MIDI object
    midi = pretty_midi.PrettyMIDI()
    
    # Create instrument track
    instrument = pretty_midi.Instrument(program=program)
    
    # Add notes
    for start, end, pitch in notes:
        note = pretty_midi.Note(
            velocity=100,
            pitch=pitch,
            start=start,
            end=end
        )
        instrument.notes.append(note)
    
    # Add instrument to MIDI
    midi.instruments.append(instrument)
    
    # Write to file
    midi.write(out_path)
