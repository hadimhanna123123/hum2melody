# 🎵 Hum2Melody

Transform your humming into beautiful MIDI melodies using AI-powered pitch detection.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![TensorFlow](https://img.shields.io/badge/TensorFlow-2.x-orange.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## ✨ Features

- **AI Pitch Detection** - Uses CREPE deep learning model for accurate pitch tracking
- **Modern Dark UI** - Beautiful, scalable interface with custom-styled components
- **Piano Roll Editor** - FL Studio-style note visualization and editing
- **Real-time Recording** - Record directly from your microphone
- **Customizable Settings** - Fine-tune voicing threshold, pitch sensitivity, smoothing, and more
- **Multiple Instruments** - Export with 8 different General MIDI instruments
- **Octave Shifting** - Transpose your melody up or down

## 📸 Screenshots

The application features a modern dark theme with:
- Recording controls with visual feedback
- Adjustable transcription settings with live preview
- Piano roll editor for precise note editing

## 🚀 Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/hum2melody.git
cd hum2melody

# Install dependencies
pip install -e .
```

> **Note:** This will install TensorFlow as a dependency (required by CREPE). Installation may take several minutes.

## 📖 Usage

### GUI Application (Recommended)

```bash
python hum2melody_gui.py
```

### Command Line Interface

```bash
# Basic usage (6 seconds, piano)
python -m hum2melody

# Custom duration and instrument
python -m hum2melody --seconds 8 --instrument "Flute" --out my_melody.mid
```

## 🎹 Available Instruments

- Acoustic Grand Piano
- Electric Piano 1
- Acoustic Guitar (steel)
- Violin
- Cello
- Trumpet
- Flute
- Synth Lead

## ⚙️ Transcription Settings

| Setting | Description | Range |
|---------|-------------|-------|
| Voicing Threshold | Sensitivity to quiet sounds | 0.1 - 0.9 |
| Pitch Change | Semitones needed to create new note | 0.2 - 3.0 |
| Min Note Duration | Filter out very short notes | 20 - 300 ms |
| Smoothing | Frames for pitch smoothing | 1 - 21 |
| Outlier Filter | Remove random pitch spikes | 5 - 24 semitones |
| Octave Shift | Transpose melody up/down | -3 to +3 octaves |

## 🔧 How It Works

1. **Records** audio from your microphone at 16 kHz (optimal for CREPE)
2. **Extracts pitch** using CREPE's deep learning model
3. **Transcribes** pitch contour to discrete MIDI notes:
   - Median filtering for smooth pitch tracking
   - Change-point detection for note boundaries
   - Outlier removal for clean output
4. **Visualizes** notes in an interactive piano roll editor
5. **Exports** as a standard MIDI file

## 🎯 Tips for Best Results

- 🎤 Hum clearly and steadily
- 🔇 Minimize background noise
- ⏱️ Hold notes for at least 100ms
- 🎵 The app works best with melodic phrases rather than rapid passages

## 📁 Project Structure

```
hum2melody/
├── hum2melody/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py          # Command-line interface
│   ├── record.py       # Audio recording
│   ├── pitch.py        # CREPE pitch extraction
│   ├── transcribe.py   # Pitch to notes conversion
│   └── midi_out.py     # MIDI file export
├── hum2melody_gui.py   # Modern GUI application
├── piano_roll.py       # Piano roll editor
├── pyproject.toml      # Package configuration
└── README.md
```

## 📄 License

MIT License - feel free to use and modify!
