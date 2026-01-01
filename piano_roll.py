"""Modern Piano Roll Editor - FL Studio-style note visualization and editing."""

import tkinter as tk
from tkinter import ttk, messagebox
import numpy as np
from typing import List, Tuple, Optional, Callable
import pygame.mixer
import pretty_midi
from pathlib import Path
import colorsys


class PianoRollTheme:
    """Modern dark theme for piano roll."""
    
    BG_DARK = "#1a1a2e"
    BG_MEDIUM = "#16213e"
    BG_LIGHT = "#0f3460"
    GRID_DARK = "#1e1e3a"
    GRID_LIGHT = "#252550"
    GRID_LINE = "#3a3a5a"
    GRID_MAJOR = "#4a4a6a"
    
    ACCENT = "#e94560"
    SUCCESS = "#00d9a5"
    INFO = "#00b4d8"
    WARNING = "#f6ad55"
    
    TEXT = "#edf2f7"
    TEXT_DIM = "#a0aec0"
    
    PLAYHEAD = "#e94560"
    SELECTION = "#ff6b6b"
    
    WHITE_KEY = "#c8c8d0"
    BLACK_KEY = "#2d2d3a"
    
    BTN_PLAY = "#48bb78"
    BTN_STOP = "#e94560"
    BTN_SAVE = "#00b4d8"


class ModernPianoRollButton(tk.Canvas):
    """Modern styled button for piano roll toolbar."""
    
    def __init__(self, parent, text="", color="#4a5568", width=100, height=36,
                 command=None, font_size=10, **kwargs):
        super().__init__(parent, width=width, height=height,
                        bg=PianoRollTheme.BG_DARK, highlightthickness=0, **kwargs)
        
        self.text = text
        self.color = color
        self.hover_color = self._lighten_color(color)
        self.width = width
        self.height = height
        self.command = command
        self.font_size = font_size
        self._enabled = True
        
        self._draw(self.color)
        
        self.bind("<Enter>", lambda e: self._draw(self.hover_color) if self._enabled else None)
        self.bind("<Leave>", lambda e: self._draw(self.color) if self._enabled else None)
        self.bind("<Button-1>", self._on_click)
    
    def _lighten_color(self, color):
        r = int(color[1:3], 16)
        g = int(color[3:5], 16)
        b = int(color[5:7], 16)
        r = min(255, int(r * 1.2))
        g = min(255, int(g * 1.2))
        b = min(255, int(b * 1.2))
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def _draw(self, color):
        self.delete("all")
        r = 6
        w, h = self.width, self.height
        
        # Rounded rectangle
        self.create_arc(0, 0, r*2, r*2, start=90, extent=90, fill=color, outline=color)
        self.create_arc(w-r*2, 0, w, r*2, start=0, extent=90, fill=color, outline=color)
        self.create_arc(0, h-r*2, r*2, h, start=180, extent=90, fill=color, outline=color)
        self.create_arc(w-r*2, h-r*2, w, h, start=270, extent=90, fill=color, outline=color)
        self.create_rectangle(r, 0, w-r, h, fill=color, outline=color)
        self.create_rectangle(0, r, r, h-r, fill=color, outline=color)
        self.create_rectangle(w-r, r, w, h-r, fill=color, outline=color)
        
        text_color = "#ffffff" if self._enabled else "#666666"
        self.create_text(w/2, h/2, text=self.text, fill=text_color,
                        font=('Segoe UI', self.font_size, 'bold'))
    
    def _on_click(self, event):
        if self._enabled and self.command:
            self.command()
    
    def config(self, **kwargs):
        if 'state' in kwargs:
            self._enabled = kwargs['state'] != tk.DISABLED
            self._draw(self.color if self._enabled else "#2d3748")


class PianoRollEditor:
    """A modern piano roll editor for visualizing and editing MIDI notes."""
    
    NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    WHITE_KEYS = [0, 2, 4, 5, 7, 9, 11]
    BLACK_KEYS = [1, 3, 6, 8, 10]
    
    def __init__(self, parent, notes: List[Tuple[float, float, int]], 
                 instrument_program: int = 0,
                 on_save_callback: Optional[Callable] = None):
        self.window = tk.Toplevel(parent)
        self.window.title("🎹 Piano Roll Editor")
        self.window.geometry("1300x750")
        self.window.configure(bg=PianoRollTheme.BG_DARK)
        self.window.minsize(900, 500)
        
        self.notes = [list(n) for n in notes]
        self.instrument_program = instrument_program
        self.on_save_callback = on_save_callback
        
        # Display settings
        self.pixels_per_second = 120
        self.row_height = 18
        self.piano_width = 70
        self.header_height = 30
        
        # Calculate range
        if notes:
            pitches = [n[2] for n in notes]
            self.min_pitch = max(36, min(pitches) - 6)
            self.max_pitch = min(96, max(pitches) + 6)
        else:
            self.min_pitch = 48
            self.max_pitch = 84
        
        if notes:
            self.total_duration = max(n[1] for n in notes) + 2.0
        else:
            self.total_duration = 5.0
        
        # Selection state
        self.selected_note_idx = None
        self.drag_mode = None
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.original_note = None
        
        # Playback state
        self.is_playing = False
        self.playback_position = 0.0
        self.playback_line = None
        
        # Note colors cache
        self.note_colors = self._generate_note_colors()
        
        self.setup_ui()
        self.draw_all()
    
    def _generate_note_colors(self):
        """Generate vibrant colors for each pitch class."""
        colors = {}
        for i in range(12):
            hue = i / 12.0
            r, g, b = colorsys.hsv_to_rgb(hue, 0.7, 0.85)
            colors[i] = f'#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}'
        return colors
    
    def setup_ui(self):
        """Create the modern user interface."""
        # Top toolbar
        toolbar = tk.Frame(self.window, bg=PianoRollTheme.BG_DARK, height=60)
        toolbar.pack(fill=tk.X, padx=15, pady=10)
        toolbar.pack_propagate(False)
        
        # Left side - playback controls
        left_controls = tk.Frame(toolbar, bg=PianoRollTheme.BG_DARK)
        left_controls.pack(side=tk.LEFT)
        
        self.play_btn = ModernPianoRollButton(
            left_controls, text="▶ Play",
            color=PianoRollTheme.BTN_PLAY,
            width=90, height=40,
            command=self.play_melody
        )
        self.play_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = ModernPianoRollButton(
            left_controls, text="⏹ Stop",
            color=PianoRollTheme.BTN_STOP,
            width=90, height=40,
            command=self.stop_playback
        )
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        # Separator
        sep1 = tk.Frame(toolbar, bg=PianoRollTheme.GRID_LINE, width=2)
        sep1.pack(side=tk.LEFT, fill=tk.Y, padx=20, pady=5)
        
        # Zoom controls
        zoom_frame = tk.Frame(toolbar, bg=PianoRollTheme.BG_DARK)
        zoom_frame.pack(side=tk.LEFT)
        
        tk.Label(zoom_frame, text="Zoom", font=('Segoe UI', 10),
                fg=PianoRollTheme.TEXT_DIM, bg=PianoRollTheme.BG_DARK).pack(side=tk.LEFT, padx=(0, 10))
        
        ModernPianoRollButton(
            zoom_frame, text="➖",
            color="#4a5568", width=40, height=36,
            command=self.zoom_out
        ).pack(side=tk.LEFT, padx=2)
        
        ModernPianoRollButton(
            zoom_frame, text="➕",
            color="#4a5568", width=40, height=36,
            command=self.zoom_in
        ).pack(side=tk.LEFT, padx=2)
        
        # Separator
        sep2 = tk.Frame(toolbar, bg=PianoRollTheme.GRID_LINE, width=2)
        sep2.pack(side=tk.LEFT, fill=tk.Y, padx=20, pady=5)
        
        # Delete button
        self.delete_btn = ModernPianoRollButton(
            toolbar, text="🗑 Delete",
            color="#e53e3e", width=100, height=40,
            command=self.delete_selected_note
        )
        self.delete_btn.pack(side=tk.LEFT, padx=5)
        self.delete_btn.config(state=tk.DISABLED)
        
        # Right side - save button
        ModernPianoRollButton(
            toolbar, text="💾 Save & Close",
            color=PianoRollTheme.BTN_SAVE,
            width=130, height=40,
            command=self.save_and_close
        ).pack(side=tk.RIGHT, padx=5)
        
        # Instructions
        instructions = tk.Label(
            toolbar,
            text="Click to select  •  Drag to move  •  Drag edges to resize  •  Double-click to add",
            font=('Segoe UI', 9),
            fg=PianoRollTheme.TEXT_DIM,
            bg=PianoRollTheme.BG_DARK
        )
        instructions.pack(side=tk.RIGHT, padx=30)
        
        # Main canvas area
        main_frame = tk.Frame(self.window, bg=PianoRollTheme.BG_DARK)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 10))
        
        # Calculate dimensions
        self.canvas_width = int(self.total_duration * self.pixels_per_second) + self.piano_width + 100
        self.canvas_height = (self.max_pitch - self.min_pitch + 1) * self.row_height + self.header_height
        
        # Scrollbars
        h_scroll = ttk.Scrollbar(main_frame, orient=tk.HORIZONTAL)
        h_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        
        v_scroll = ttk.Scrollbar(main_frame, orient=tk.VERTICAL)
        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.canvas = tk.Canvas(
            main_frame,
            bg=PianoRollTheme.BG_MEDIUM,
            highlightthickness=0,
            scrollregion=(0, 0, self.canvas_width, self.canvas_height),
            xscrollcommand=h_scroll.set,
            yscrollcommand=v_scroll.set
        )
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        h_scroll.config(command=self.canvas.xview)
        v_scroll.config(command=self.canvas.yview)
        
        # Bind events
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Double-Button-1>", self.on_double_click)
        self.canvas.bind("<Delete>", lambda e: self.delete_selected_note())
        self.window.bind("<Escape>", lambda e: self.deselect_note())
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        
        # Status bar
        status_frame = tk.Frame(self.window, bg=PianoRollTheme.BG_LIGHT, height=35)
        status_frame.pack(fill=tk.X, padx=15, pady=(0, 10))
        status_frame.pack_propagate(False)
        
        self.status_var = tk.StringVar(value=f"Notes: {len(self.notes)}")
        self.status_label = tk.Label(
            status_frame, textvariable=self.status_var,
            font=('Segoe UI', 10),
            fg=PianoRollTheme.TEXT,
            bg=PianoRollTheme.BG_LIGHT,
            anchor=tk.W, padx=15
        )
        self.status_label.pack(side=tk.LEFT, fill=tk.Y)
    
    def _on_mousewheel(self, event):
        """Handle mouse wheel for scrolling."""
        self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    def pitch_to_y(self, pitch: int) -> int:
        return (self.max_pitch - pitch) * self.row_height + self.header_height
    
    def y_to_pitch(self, y: int) -> int:
        return self.max_pitch - int((y - self.header_height) / self.row_height)
    
    def time_to_x(self, time_sec: float) -> int:
        return int(time_sec * self.pixels_per_second) + self.piano_width
    
    def x_to_time(self, x: int) -> float:
        return max(0, (x - self.piano_width) / self.pixels_per_second)
    
    def get_note_name(self, pitch: int) -> str:
        octave = (pitch // 12) - 1
        note = self.NOTE_NAMES[pitch % 12]
        return f"{note}{octave}"
    
    def draw_all(self):
        """Draw the complete piano roll."""
        self.canvas.delete("all")
        self.draw_header()
        self.draw_grid()
        self.draw_piano_keys()
        self.draw_notes()
    
    def draw_header(self):
        """Draw the time header."""
        # Header background
        self.canvas.create_rectangle(
            0, 0, self.canvas_width, self.header_height,
            fill=PianoRollTheme.BG_DARK, outline=PianoRollTheme.BG_DARK
        )
        
        # Time markers
        for t in np.arange(0, self.total_duration + 0.5, 0.5):
            x = self.time_to_x(t)
            if t % 1.0 < 0.01:
                # Major marker (every second)
                self.canvas.create_line(
                    x, self.header_height - 15, x, self.header_height,
                    fill=PianoRollTheme.TEXT_DIM, width=2
                )
                self.canvas.create_text(
                    x, self.header_height - 20,
                    text=f"{int(t)}s", fill=PianoRollTheme.TEXT,
                    font=('Segoe UI', 9, 'bold')
                )
            else:
                # Minor marker
                self.canvas.create_line(
                    x, self.header_height - 8, x, self.header_height,
                    fill=PianoRollTheme.GRID_LINE
                )
    
    def draw_grid(self):
        """Draw the background grid."""
        # Draw horizontal rows
        for pitch in range(self.min_pitch, self.max_pitch + 1):
            y = self.pitch_to_y(pitch)
            
            is_black = (pitch % 12) in self.BLACK_KEYS
            color = PianoRollTheme.GRID_DARK if is_black else PianoRollTheme.GRID_LIGHT
            
            self.canvas.create_rectangle(
                self.piano_width, y,
                self.canvas_width, y + self.row_height,
                fill=color, outline=PianoRollTheme.GRID_LINE, width=0.5
            )
        
        # Draw vertical lines
        for t in np.arange(0, self.total_duration + 0.5, 0.25):
            x = self.time_to_x(t)
            if t % 1.0 < 0.01:
                color = PianoRollTheme.GRID_MAJOR
                width = 1
            elif t % 0.5 < 0.01:
                color = PianoRollTheme.GRID_LINE
                width = 1
            else:
                color = PianoRollTheme.GRID_LINE
                width = 0.5
            
            self.canvas.create_line(
                x, self.header_height, x, self.canvas_height,
                fill=color, width=width
            )
    
    def draw_piano_keys(self):
        """Draw piano keys on the left side."""
        # Piano background
        self.canvas.create_rectangle(
            0, self.header_height, self.piano_width, self.canvas_height,
            fill=PianoRollTheme.BG_DARK, outline=PianoRollTheme.BG_DARK
        )
        
        for pitch in range(self.min_pitch, self.max_pitch + 1):
            y = self.pitch_to_y(pitch)
            is_black = (pitch % 12) in self.BLACK_KEYS
            
            if is_black:
                # Black key
                self.canvas.create_rectangle(
                    0, y + 1, self.piano_width - 15, y + self.row_height - 1,
                    fill=PianoRollTheme.BLACK_KEY,
                    outline=PianoRollTheme.GRID_LINE
                )
            else:
                # White key
                self.canvas.create_rectangle(
                    0, y + 1, self.piano_width, y + self.row_height - 1,
                    fill=PianoRollTheme.WHITE_KEY,
                    outline=PianoRollTheme.GRID_LINE
                )
            
            # Label C notes
            if pitch % 12 == 0:
                self.canvas.create_text(
                    self.piano_width - 8, y + self.row_height // 2,
                    text=self.get_note_name(pitch),
                    fill=PianoRollTheme.TEXT if is_black else '#333333',
                    font=('Segoe UI', 8, 'bold'),
                    anchor='e'
                )
    
    def draw_notes(self):
        """Draw all notes."""
        for i, (start, end, pitch) in enumerate(self.notes):
            self.draw_note(i, start, end, pitch)
    
    def draw_note(self, idx: int, start: float, end: float, pitch: int):
        """Draw a single note."""
        x1 = self.time_to_x(start)
        x2 = self.time_to_x(end)
        y1 = self.pitch_to_y(pitch)
        y2 = y1 + self.row_height
        
        # Ensure minimum width
        if x2 - x1 < 4:
            x2 = x1 + 4
        
        if idx == self.selected_note_idx:
            fill_color = PianoRollTheme.SELECTION
            outline_color = '#ffffff'
            outline_width = 2
        else:
            fill_color = self.note_colors[pitch % 12]
            outline_color = self._darken_color(fill_color)
            outline_width = 1
        
        # Note body with slight padding
        self.canvas.create_rectangle(
            x1 + 1, y1 + 2, x2 - 1, y2 - 2,
            fill=fill_color, outline=outline_color, width=outline_width,
            tags=f"note_{idx}"
        )
        
        # Add subtle gradient effect (highlight at top)
        highlight_color = self._lighten_color(fill_color)
        self.canvas.create_line(
            x1 + 2, y1 + 3, x2 - 2, y1 + 3,
            fill=highlight_color, width=1
        )
        
        # Resize handles for selected note
        if idx == self.selected_note_idx:
            handle_width = 6
            # Left handle
            self.canvas.create_rectangle(
                x1, y1 + 2, x1 + handle_width, y2 - 2,
                fill='#ffffff', outline='#ffffff',
                tags="handle_start"
            )
            # Right handle
            self.canvas.create_rectangle(
                x2 - handle_width, y1 + 2, x2, y2 - 2,
                fill='#ffffff', outline='#ffffff',
                tags="handle_end"
            )
    
    def _lighten_color(self, color):
        r = int(color[1:3], 16)
        g = int(color[3:5], 16)
        b = int(color[5:7], 16)
        r = min(255, int(r * 1.3))
        g = min(255, int(g * 1.3))
        b = min(255, int(b * 1.3))
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def _darken_color(self, color):
        r = int(color[1:3], 16)
        g = int(color[3:5], 16)
        b = int(color[5:7], 16)
        r = int(r * 0.7)
        g = int(g * 0.7)
        b = int(b * 0.7)
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def find_note_at(self, x: int, y: int) -> Optional[int]:
        """Find note index at canvas position."""
        if y < self.header_height:
            return None
        
        time_pos = self.x_to_time(x)
        pitch = self.y_to_pitch(y)
        
        for i, (start, end, p) in enumerate(self.notes):
            if start <= time_pos <= end and p == pitch:
                return i
        return None
    
    def on_click(self, event):
        """Handle mouse click."""
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        
        if y < self.header_height:
            return
        
        # Check resize handles first
        if self.selected_note_idx is not None:
            items = self.canvas.find_overlapping(x-3, y-3, x+3, y+3)
            for item in items:
                tags = self.canvas.gettags(item)
                if "handle_start" in tags:
                    self.drag_mode = 'resize_start'
                    self.drag_start_x = x
                    self.original_note = list(self.notes[self.selected_note_idx])
                    return
                elif "handle_end" in tags:
                    self.drag_mode = 'resize_end'
                    self.drag_start_x = x
                    self.original_note = list(self.notes[self.selected_note_idx])
                    return
        
        note_idx = self.find_note_at(x, y)
        
        if note_idx is not None:
            self.selected_note_idx = note_idx
            self.delete_btn.config(state=tk.NORMAL)
            self.drag_mode = 'move'
            self.drag_start_x = x
            self.drag_start_y = y
            self.original_note = list(self.notes[note_idx])
            self.draw_all()
            self.update_status()
        else:
            self.deselect_note()
    
    def on_drag(self, event):
        """Handle mouse drag."""
        if self.selected_note_idx is None or self.original_note is None:
            return
        
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        
        note = self.notes[self.selected_note_idx]
        
        if self.drag_mode == 'move':
            dx = x - self.drag_start_x
            dy = y - self.drag_start_y
            
            dt = dx / self.pixels_per_second
            dp = -int(dy / self.row_height)
            
            new_start = max(0, self.original_note[0] + dt)
            duration = self.original_note[1] - self.original_note[0]
            new_end = new_start + duration
            
            new_pitch = max(self.min_pitch, min(self.max_pitch, self.original_note[2] + dp))
            
            note[0] = new_start
            note[1] = new_end
            note[2] = new_pitch
            
        elif self.drag_mode == 'resize_start':
            new_start = self.x_to_time(x)
            new_start = max(0, min(note[1] - 0.05, new_start))
            note[0] = new_start
            
        elif self.drag_mode == 'resize_end':
            new_end = self.x_to_time(x)
            new_end = max(note[0] + 0.05, new_end)
            note[1] = new_end
        
        self.draw_all()
        self.update_status()
    
    def on_release(self, event):
        """Handle mouse release."""
        self.drag_mode = None
        self.original_note = None
    
    def on_double_click(self, event):
        """Handle double-click to add a new note."""
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        
        if x < self.piano_width or y < self.header_height:
            return
        
        time_pos = self.x_to_time(x)
        pitch = self.y_to_pitch(y)
        
        # Add new note
        new_note = [time_pos, time_pos + 0.5, pitch]
        self.notes.append(new_note)
        self.selected_note_idx = len(self.notes) - 1
        self.delete_btn.config(state=tk.NORMAL)
        
        self.draw_all()
        self.update_status()
    
    def delete_selected_note(self):
        """Delete the currently selected note."""
        if self.selected_note_idx is not None:
            del self.notes[self.selected_note_idx]
            self.selected_note_idx = None
            self.delete_btn.config(state=tk.DISABLED)
            self.draw_all()
            self.update_status()
    
    def deselect_note(self):
        """Deselect current note."""
        self.selected_note_idx = None
        self.delete_btn.config(state=tk.DISABLED)
        self.draw_all()
        self.update_status()
    
    def zoom_in(self):
        """Zoom in."""
        self.pixels_per_second = min(400, self.pixels_per_second + 30)
        self.canvas_width = int(self.total_duration * self.pixels_per_second) + self.piano_width + 100
        self.canvas.config(scrollregion=(0, 0, self.canvas_width, self.canvas_height))
        self.draw_all()
    
    def zoom_out(self):
        """Zoom out."""
        self.pixels_per_second = max(30, self.pixels_per_second - 30)
        self.canvas_width = int(self.total_duration * self.pixels_per_second) + self.piano_width + 100
        self.canvas.config(scrollregion=(0, 0, self.canvas_width, self.canvas_height))
        self.draw_all()
    
    def update_status(self):
        """Update status bar."""
        if self.selected_note_idx is not None:
            note = self.notes[self.selected_note_idx]
            name = self.get_note_name(note[2])
            duration = note[1] - note[0]
            self.status_var.set(
                f"📝 Selected: {name} (MIDI {note[2]})  |  "
                f"⏱ Time: {note[0]:.2f}s - {note[1]:.2f}s  |  "
                f"⏳ Duration: {duration:.2f}s  |  "
                f"🎵 Total notes: {len(self.notes)}"
            )
        else:
            self.status_var.set(f"🎵 Total notes: {len(self.notes)}")
    
    def play_melody(self):
        """Play the current notes."""
        if self.is_playing:
            return
        
        temp_path = Path("temp_piano_roll.mid")
        midi = pretty_midi.PrettyMIDI()
        instrument = pretty_midi.Instrument(program=self.instrument_program)
        
        for start, end, pitch in self.notes:
            note = pretty_midi.Note(
                velocity=100,
                pitch=int(pitch),
                start=float(start),
                end=float(end)
            )
            instrument.notes.append(note)
        
        midi.instruments.append(instrument)
        midi.write(str(temp_path))
        
        try:
            pygame.mixer.music.load(str(temp_path))
            pygame.mixer.music.play()
            self.is_playing = True
            self.play_btn.config(state=tk.DISABLED)
            
            self.playback_position = 0.0
            self.animate_playhead()
            self.check_playback()
        except Exception as e:
            messagebox.showerror("Playback Error", str(e))
    
    def animate_playhead(self):
        """Animate the playhead during playback."""
        if not self.is_playing:
            if self.playback_line:
                self.canvas.delete(self.playback_line)
                self.playback_line = None
            return
        
        self.playback_position += 0.03
        
        if self.playback_line:
            self.canvas.delete(self.playback_line)
        
        x = self.time_to_x(self.playback_position)
        self.playback_line = self.canvas.create_line(
            x, self.header_height, x, self.canvas_height,
            fill=PianoRollTheme.PLAYHEAD, width=2
        )
        
        self.window.after(30, self.animate_playhead)
    
    def check_playback(self):
        """Check if playback has finished."""
        if pygame.mixer.music.get_busy():
            self.window.after(100, self.check_playback)
        else:
            self.is_playing = False
            self.play_btn.config(state=tk.NORMAL)
            if self.playback_line:
                self.canvas.delete(self.playback_line)
                self.playback_line = None
    
    def stop_playback(self):
        """Stop playback."""
        pygame.mixer.music.stop()
        self.is_playing = False
        self.play_btn.config(state=tk.NORMAL)
        if self.playback_line:
            self.canvas.delete(self.playback_line)
            self.playback_line = None
    
    def save_and_close(self):
        """Save edited notes and close."""
        edited_notes = [(float(s), float(e), int(p)) for s, e, p in self.notes]
        
        if self.on_save_callback:
            self.on_save_callback(edited_notes)
        
        temp_path = Path("temp_piano_roll.mid")
        if temp_path.exists():
            try:
                temp_path.unlink()
            except:
                pass
        
        self.window.destroy()
