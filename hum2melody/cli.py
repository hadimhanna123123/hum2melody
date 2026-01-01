"""Command-line interface for Hum2Melody."""

import argparse
import sys
from pathlib import Path

from .record import record_audio
from .pitch import extract_pitch
from .transcribe import contour_to_notes
from .midi_out import write_midi, INSTRUMENTS


def main():
    """Main entry point for CLI."""
    parser = argparse.ArgumentParser(
        description="Convert humming to MIDI with instrument selection"
    )
    parser.add_argument(
        "--seconds",
        type=float,
        default=6.0,
        help="Recording duration in seconds (default: 6)"
    )
    parser.add_argument(
        "--instrument",
        type=str,
        default="Acoustic Grand Piano",
        help="Instrument name (default: Acoustic Grand Piano)"
    )
    parser.add_argument(
        "--out",
        type=str,
        default="melody.mid",
        help="Output MIDI file path (default: melody.mid)"
    )
    
    args = parser.parse_args()
    
    # Validate instrument
    if args.instrument not in INSTRUMENTS:
        print(f"Error: Unknown instrument '{args.instrument}'")
        print("\nAvailable instruments:")
        for name in INSTRUMENTS.keys():
            print(f"  - {name}")
        sys.exit(2)
    
    program = INSTRUMENTS[args.instrument]
    
    try:
        # Step 1: Record audio
        audio = record_audio(args.seconds, sr=16000)
        
        # Step 2: Extract pitch with CREPE
        print("Processing...")
        time, frequency, confidence, activation = extract_pitch(audio, sr=16000)
        
        # Step 3: Transcribe to notes
        notes = contour_to_notes(time, frequency, confidence)
        
        # Step 4: Write MIDI
        write_midi(notes, program, args.out)
        
        print(f"Saved: {args.out}")
        
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
