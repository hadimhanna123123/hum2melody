"""Modern GUI application for Hum2Melody with record, play, and save controls."""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import numpy as np
import sounddevice as sd
import pygame.mixer
from pathlib import Path

from hum2melody.pitch import extract_pitch
from hum2melody.transcribe import contour_to_notes
from hum2melody.midi_out import write_midi, INSTRUMENTS
from piano_roll import PianoRollEditor


class ModernTheme:
    """Modern dark theme colors and styles."""
    
    # Colors
    BG_DARK = "#1a1a2e"
    BG_MEDIUM = "#16213e"
    BG_LIGHT = "#0f3460"
    ACCENT = "#e94560"
    ACCENT_HOVER = "#ff6b6b"
    SUCCESS = "#00d9a5"
    WARNING = "#ffc107"
    INFO = "#00b4d8"
    TEXT = "#edf2f7"
    TEXT_DIM = "#a0aec0"
    BORDER = "#2d3748"
    
    # Button colors
    BTN_RECORD = "#e94560"
    BTN_STOP = "#4a5568"
    BTN_PLAY = "#00b4d8"
    BTN_SAVE = "#f6ad55"
    BTN_EDIT = "#9f7aea"
    BTN_PROCESS = "#48bb78"
    BTN_REPROCESS = "#667eea"
    
    @classmethod
    def configure_styles(cls, style: ttk.Style):
        """Configure ttk styles for modern look."""
        style.theme_use('clam')
        
        # Configure main frame
        style.configure('Main.TFrame', background=cls.BG_DARK)
        style.configure('Card.TFrame', background=cls.BG_MEDIUM)
        
        # Labels
        style.configure('Title.TLabel', 
                       background=cls.BG_DARK, 
                       foreground=cls.TEXT,
                       font=('Segoe UI', 28, 'bold'))
        
        style.configure('Subtitle.TLabel',
                       background=cls.BG_DARK,
                       foreground=cls.TEXT_DIM,
                       font=('Segoe UI', 11))
        
        style.configure('Status.TLabel',
                       background=cls.BG_DARK,
                       foreground=cls.INFO,
                       font=('Segoe UI', 12))
        
        style.configure('Card.TLabel',
                       background=cls.BG_MEDIUM,
                       foreground=cls.TEXT,
                       font=('Segoe UI', 10))
        
        style.configure('CardTitle.TLabel',
                       background=cls.BG_MEDIUM,
                       foreground=cls.TEXT,
                       font=('Segoe UI', 12, 'bold'))
        
        style.configure('Dim.TLabel',
                       background=cls.BG_MEDIUM,
                       foreground=cls.TEXT_DIM,
                       font=('Segoe UI', 9))
        
        style.configure('Footer.TLabel',
                       background=cls.BG_DARK,
                       foreground=cls.TEXT_DIM,
                       font=('Segoe UI', 9))
        
        # Label frames
        style.configure('Card.TLabelframe',
                       background=cls.BG_MEDIUM,
                       foreground=cls.TEXT,
                       bordercolor=cls.BORDER,
                       relief='flat')
        
        style.configure('Card.TLabelframe.Label',
                       background=cls.BG_MEDIUM,
                       foreground=cls.ACCENT,
                       font=('Segoe UI', 11, 'bold'))
        
        # Scales (sliders)
        style.configure('Modern.Horizontal.TScale',
                       background=cls.BG_MEDIUM,
                       troughcolor=cls.BG_LIGHT,
                       sliderthickness=20)
        
        # Combobox
        style.configure('Modern.TCombobox',
                       fieldbackground=cls.BG_LIGHT,
                       background=cls.BG_LIGHT,
                       foreground=cls.TEXT,
                       arrowcolor=cls.TEXT,
                       bordercolor=cls.BORDER,
                       selectbackground=cls.ACCENT,
                       selectforeground=cls.TEXT)
        
        style.map('Modern.TCombobox',
                 fieldbackground=[('readonly', cls.BG_LIGHT)],
                 selectbackground=[('readonly', cls.ACCENT)])


class ModernButton(tk.Canvas):
    """A modern styled button with hover effects."""
    
    def __init__(self, parent, text="", icon="", color="#4a5568", 
                 hover_color=None, text_color="#ffffff", width=140, height=45,
                 command=None, font_size=11, corner_radius=8, **kwargs):
        # Get parent background - handle both tk and ttk widgets
        try:
            parent_bg = parent.cget('bg')
        except tk.TclError:
            parent_bg = ModernTheme.BG_MEDIUM
        
        super().__init__(parent, width=width, height=height, 
                        bg=parent_bg, highlightthickness=0, **kwargs)
        
        self.text = text
        self.icon = icon
        self.color = color
        self.hover_color = hover_color or self._lighten_color(color)
        self.text_color = text_color
        self.disabled_color = "#2d3748"
        self.command = command
        self.font_size = font_size
        self.corner_radius = corner_radius
        self.width = width
        self.height = height
        self._enabled = True
        self._pressed = False
        
        self._draw_button(self.color)
        
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
    
    def _lighten_color(self, color):
        """Create a lighter version of a color."""
        r = int(color[1:3], 16)
        g = int(color[3:5], 16)
        b = int(color[5:7], 16)
        factor = 1.2
        r = min(255, int(r * factor))
        g = min(255, int(g * factor))
        b = min(255, int(b * factor))
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def _draw_button(self, fill_color):
        """Draw the button with rounded corners."""
        self.delete("all")
        
        r = self.corner_radius
        w = self.width
        h = self.height
        
        # Draw rounded rectangle
        self.create_arc(0, 0, r*2, r*2, start=90, extent=90, fill=fill_color, outline=fill_color)
        self.create_arc(w-r*2, 0, w, r*2, start=0, extent=90, fill=fill_color, outline=fill_color)
        self.create_arc(0, h-r*2, r*2, h, start=180, extent=90, fill=fill_color, outline=fill_color)
        self.create_arc(w-r*2, h-r*2, w, h, start=270, extent=90, fill=fill_color, outline=fill_color)
        
        self.create_rectangle(r, 0, w-r, h, fill=fill_color, outline=fill_color)
        self.create_rectangle(0, r, r, h-r, fill=fill_color, outline=fill_color)
        self.create_rectangle(w-r, r, w, h-r, fill=fill_color, outline=fill_color)
        
        # Draw text
        display_text = f"{self.icon} {self.text}".strip() if self.icon else self.text
        text_color = self.text_color if self._enabled else "#718096"
        self.create_text(w/2, h/2, text=display_text, 
                        fill=text_color, font=('Segoe UI', self.font_size, 'bold'))
    
    def _on_enter(self, event):
        if self._enabled:
            self._draw_button(self.hover_color)
    
    def _on_leave(self, event):
        if self._enabled:
            self._draw_button(self.color)
        self._pressed = False
    
    def _on_press(self, event):
        if self._enabled:
            self._pressed = True
            darker = self._darken_color(self.color)
            self._draw_button(darker)
    
    def _on_release(self, event):
        if self._enabled and self._pressed and self.command:
            self._draw_button(self.hover_color)
            self.command()
        self._pressed = False
    
    def _darken_color(self, color):
        """Create a darker version of a color."""
        r = int(color[1:3], 16)
        g = int(color[3:5], 16)
        b = int(color[5:7], 16)
        factor = 0.8
        r = int(r * factor)
        g = int(g * factor)
        b = int(b * factor)
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def config(self, **kwargs):
        if 'state' in kwargs:
            self._enabled = kwargs['state'] != tk.DISABLED
            if self._enabled:
                self._draw_button(self.color)
            else:
                self._draw_button(self.disabled_color)
    
    def configure(self, **kwargs):
        self.config(**kwargs)


class ModernSlider(ttk.Frame):
    """A modern slider with label and value display."""
    
    def __init__(self, parent, label="", from_=0, to=100, resolution=1,
                 default=50, hint="", variable=None, **kwargs):
        super().__init__(parent, style='Card.TFrame')
        
        self.variable = variable or tk.DoubleVar(value=default)
        
        # Container with proper padding
        self.columnconfigure(1, weight=1)
        
        # Label
        self.label = ttk.Label(self, text=label, style='Card.TLabel', width=22, anchor='w')
        self.label.grid(row=0, column=0, sticky='w', padx=(0, 10))
        
        # Slider frame
        slider_frame = ttk.Frame(self, style='Card.TFrame')
        slider_frame.grid(row=0, column=1, sticky='ew')
        slider_frame.columnconfigure(0, weight=1)
        
        # Scale
        self.scale = ttk.Scale(
            slider_frame, from_=from_, to=to,
            orient='horizontal', variable=self.variable,
            command=self._on_change
        )
        self.scale.grid(row=0, column=0, sticky='ew', padx=(0, 10))
        
        # Value display
        self.value_label = ttk.Label(slider_frame, text=str(default), 
                                     style='Card.TLabel', width=6, anchor='e')
        self.value_label.grid(row=0, column=1)
        
        # Hint
        if hint:
            self.hint_label = ttk.Label(self, text=hint, style='Dim.TLabel')
            self.hint_label.grid(row=1, column=0, columnspan=2, sticky='w', pady=(2, 0))
        
        self.resolution = resolution
        self._on_change(None)
    
    def _on_change(self, value):
        """Update value display when slider changes."""
        val = self.variable.get()
        if self.resolution >= 1:
            display = f"{int(val)}"
        else:
            display = f"{val:.2f}"
        self.value_label.config(text=display)
    
    def get(self):
        return self.variable.get()


class Hum2MelodyGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Hum2Melody")
        self.root.geometry("800x900")
        self.root.minsize(700, 800)
        self.root.configure(bg=ModernTheme.BG_DARK)
        
        # Configure styles
        self.style = ttk.Style()
        ModernTheme.configure_styles(self.style)
        
        # State
        self.is_recording = False
        self.recorded_audio = None
        self.sample_rate = 16000
        self.audio_buffer = []
        self.current_midi_path = None
        
        # Cached pitch data
        self.cached_time = None
        self.cached_frequency = None
        self.cached_confidence = None
        
        # Current notes for editing
        self.current_notes = []
        
        # Initialize pygame for MIDI playback
        pygame.mixer.init()
        
        self.setup_ui()
    
    def setup_ui(self):
        """Create the modern user interface."""
        # Main container with scrollbar for scalability
        self.main_canvas = tk.Canvas(self.root, bg=ModernTheme.BG_DARK, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self.root, orient="vertical", command=self.main_canvas.yview)
        self.scrollable_frame = ttk.Frame(self.main_canvas, style='Main.TFrame')
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all"))
        )
        
        self.canvas_frame = self.main_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.main_canvas.configure(yscrollcommand=self.scrollbar.set)
        
        # Bind mouse wheel
        self.main_canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        
        # Make canvas resize with window
        self.root.bind("<Configure>", self._on_window_resize)
        
        self.scrollbar.pack(side="right", fill="y")
        self.main_canvas.pack(side="left", fill="both", expand=True)
        
        # Content padding
        content = ttk.Frame(self.scrollable_frame, style='Main.TFrame')
        content.pack(fill='both', expand=True, padx=30, pady=20)
        
        # === HEADER ===
        header = ttk.Frame(content, style='Main.TFrame')
        header.pack(fill='x', pady=(0, 20))
        
        title = ttk.Label(header, text="🎵 Hum2Melody", style='Title.TLabel')
        title.pack()
        
        subtitle = ttk.Label(header, text="Transform your humming into beautiful melodies", 
                            style='Subtitle.TLabel')
        subtitle.pack(pady=(5, 0))
        
        # === STATUS ===
        self.status_frame = tk.Frame(content, bg=ModernTheme.BG_LIGHT, height=50)
        self.status_frame.pack(fill='x', pady=(0, 20))
        self.status_frame.pack_propagate(False)
        
        self.status_label = tk.Label(
            self.status_frame,
            text="● Ready to record",
            font=('Segoe UI', 12),
            fg=ModernTheme.INFO,
            bg=ModernTheme.BG_LIGHT,
            padx=20
        )
        self.status_label.pack(side='left', pady=12)
        
        # === RECORDING SECTION ===
        rec_card = ttk.LabelFrame(content, text="  Recording  ", style='Card.TLabelframe', padding=20)
        rec_card.pack(fill='x', pady=(0, 15))
        
        rec_buttons = ttk.Frame(rec_card, style='Card.TFrame')
        rec_buttons.pack()
        
        self.record_btn = ModernButton(
            rec_buttons, text="Record", icon="⏺",
            color=ModernTheme.BTN_RECORD,
            width=150, height=55, font_size=13,
            command=self.start_recording
        )
        self.record_btn.pack(side='left', padx=10)
        
        self.stop_btn = ModernButton(
            rec_buttons, text="Stop", icon="⏹",
            color=ModernTheme.BTN_STOP,
            width=150, height=55, font_size=13,
            command=self.stop_recording
        )
        self.stop_btn.pack(side='left', padx=10)
        self.stop_btn.config(state=tk.DISABLED)
        
        self.playback_audio_btn = ModernButton(
            rec_buttons, text="Play Hum", icon="🎧",
            color=ModernTheme.BTN_EDIT,
            width=150, height=55, font_size=13,
            command=self.play_recorded_audio
        )
        self.playback_audio_btn.pack(side='left', padx=10)
        self.playback_audio_btn.config(state=tk.DISABLED)
        
        # === SETTINGS SECTION ===
        settings_card = ttk.LabelFrame(content, text="  ⚙️ Transcription Settings  ", 
                                       style='Card.TLabelframe', padding=20)
        settings_card.pack(fill='x', pady=(0, 15))
        
        # Sliders container
        sliders_frame = ttk.Frame(settings_card, style='Card.TFrame')
        sliders_frame.pack(fill='x')
        
        self.voicing_var = tk.DoubleVar(value=0.4)
        self.voicing_slider = ModernSlider(
            sliders_frame, label="Voicing Threshold",
            from_=0.1, to=0.9, resolution=0.05, default=0.4,
            hint="Lower = more sensitive to quiet sounds",
            variable=self.voicing_var
        )
        self.voicing_slider.pack(fill='x', pady=8)
        
        self.pitch_change_var = tk.DoubleVar(value=0.8)
        self.pitch_change_slider = ModernSlider(
            sliders_frame, label="Pitch Change (semitones)",
            from_=0.2, to=3.0, resolution=0.1, default=0.8,
            hint="Higher = fewer separate notes",
            variable=self.pitch_change_var
        )
        self.pitch_change_slider.pack(fill='x', pady=8)
        
        self.min_note_var = tk.IntVar(value=80)
        self.min_note_slider = ModernSlider(
            sliders_frame, label="Min Note Duration (ms)",
            from_=20, to=300, resolution=10, default=80,
            hint="Filter out very short notes",
            variable=self.min_note_var
        )
        self.min_note_slider.pack(fill='x', pady=8)
        
        self.smoothing_var = tk.IntVar(value=7)
        self.smoothing_slider = ModernSlider(
            sliders_frame, label="Smoothing (frames)",
            from_=1, to=21, resolution=2, default=7,
            hint="Higher = smoother pitch tracking",
            variable=self.smoothing_var
        )
        self.smoothing_slider.pack(fill='x', pady=8)
        
        self.outlier_var = tk.IntVar(value=10)
        self.outlier_slider = ModernSlider(
            sliders_frame, label="Outlier Filter (semitones)",
            from_=5, to=24, resolution=1, default=10,
            hint="Remove random pitch spikes",
            variable=self.outlier_var
        )
        self.outlier_slider.pack(fill='x', pady=8)
        
        self.octave_var = tk.IntVar(value=0)
        self.octave_slider = ModernSlider(
            sliders_frame, label="Octave Shift",
            from_=-3, to=3, resolution=1, default=0,
            hint="Shift melody up or down by octaves",
            variable=self.octave_var
        )
        self.octave_slider.pack(fill='x', pady=8)
        
        # Instrument selection
        inst_frame = ttk.Frame(settings_card, style='Card.TFrame')
        inst_frame.pack(fill='x', pady=(15, 5))
        
        ttk.Label(inst_frame, text="Instrument", style='Card.TLabel', width=22, anchor='w').pack(side='left')
        
        self.instrument_var = tk.StringVar(value="Acoustic Grand Piano")
        self.instrument_combo = ttk.Combobox(
            inst_frame,
            textvariable=self.instrument_var,
            values=list(INSTRUMENTS.keys()),
            state="readonly",
            width=30,
            style='Modern.TCombobox'
        )
        self.instrument_combo.pack(side='left', padx=10)
        
        # === PROCESS SECTION ===
        process_card = ttk.LabelFrame(content, text="  🎹 Process  ", style='Card.TLabelframe', padding=20)
        process_card.pack(fill='x', pady=(0, 15))
        
        process_buttons = ttk.Frame(process_card, style='Card.TFrame')
        process_buttons.pack()
        
        self.process_btn = ModernButton(
            process_buttons, text="Convert to Melody", icon="🎵",
            color=ModernTheme.BTN_PROCESS,
            width=200, height=55, font_size=12,
            command=self.process_audio
        )
        self.process_btn.pack(side='left', padx=10)
        self.process_btn.config(state=tk.DISABLED)
        
        self.reprocess_btn = ModernButton(
            process_buttons, text="Re-process", icon="🔄",
            color=ModernTheme.BTN_REPROCESS,
            width=160, height=55, font_size=12,
            command=self.reprocess_audio
        )
        self.reprocess_btn.pack(side='left', padx=10)
        self.reprocess_btn.config(state=tk.DISABLED)
        
        # === OUTPUT SECTION ===
        output_card = ttk.LabelFrame(content, text="  🎶 Output  ", style='Card.TLabelframe', padding=20)
        output_card.pack(fill='x', pady=(0, 15))
        
        output_buttons = ttk.Frame(output_card, style='Card.TFrame')
        output_buttons.pack()
        
        self.play_btn = ModernButton(
            output_buttons, text="Play Melody", icon="▶",
            color=ModernTheme.BTN_PLAY,
            width=150, height=50, font_size=11,
            command=self.play_melody
        )
        self.play_btn.pack(side='left', padx=8)
        self.play_btn.config(state=tk.DISABLED)
        
        self.edit_btn = ModernButton(
            output_buttons, text="Edit Notes", icon="🎹",
            color=ModernTheme.BTN_EDIT,
            width=150, height=50, font_size=11,
            command=self.open_piano_roll
        )
        self.edit_btn.pack(side='left', padx=8)
        self.edit_btn.config(state=tk.DISABLED)
        
        self.save_btn = ModernButton(
            output_buttons, text="Save MIDI", icon="💾",
            color=ModernTheme.BTN_SAVE,
            width=150, height=50, font_size=11,
            command=self.save_midi
        )
        self.save_btn.pack(side='left', padx=8)
        self.save_btn.config(state=tk.DISABLED)
        
        # === FOOTER ===
        footer = ttk.Frame(content, style='Main.TFrame')
        footer.pack(fill='x', pady=(20, 0))
        
        footer_text = ttk.Label(
            footer, 
            text="Tip: Record your melody, adjust settings, then use the piano roll to fine-tune notes",
            style='Footer.TLabel'
        )
        footer_text.pack()
    
    def _on_mousewheel(self, event):
        """Handle mouse wheel scrolling."""
        self.main_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    def _on_window_resize(self, event):
        """Handle window resize to make canvas fill width."""
        if event.widget == self.root:
            canvas_width = event.width - self.scrollbar.winfo_width()
            self.main_canvas.itemconfig(self.canvas_frame, width=canvas_width)
    
    def update_status(self, message, color="blue"):
        """Update status label with color."""
        color_map = {
            "blue": ModernTheme.INFO,
            "green": ModernTheme.SUCCESS,
            "red": ModernTheme.ACCENT,
            "orange": ModernTheme.WARNING,
            "purple": ModernTheme.BTN_EDIT
        }
        fg_color = color_map.get(color, color)
        self.status_label.config(text=f"● {message}", fg=fg_color)
        self.root.update()
    
    def start_recording(self):
        """Start recording audio from microphone."""
        self.is_recording = True
        self.audio_buffer = []
        
        self.record_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.playback_audio_btn.config(state=tk.DISABLED)
        self.process_btn.config(state=tk.DISABLED)
        self.play_btn.config(state=tk.DISABLED)
        self.save_btn.config(state=tk.DISABLED)
        self.edit_btn.config(state=tk.DISABLED)
        
        self.update_status("Recording... (click Stop when done)", "red")
        
        # Start recording in a separate thread
        self.recording_thread = threading.Thread(target=self._record_audio)
        self.recording_thread.start()
    
    def _record_audio(self):
        """Background thread for audio recording."""
        def callback(indata, frames, time, status):
            if self.is_recording:
                self.audio_buffer.append(indata.copy())
        
        try:
            with sd.InputStream(
                callback=callback,
                channels=1,
                samplerate=self.sample_rate,
                dtype='float32'
            ):
                while self.is_recording:
                    sd.sleep(100)
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Recording Error", str(e)))
    
    def stop_recording(self):
        """Stop recording."""
        self.is_recording = False
        
        if self.audio_buffer:
            self.recorded_audio = np.concatenate(self.audio_buffer, axis=0).flatten()
            self.recorded_audio = self.recorded_audio - np.mean(self.recorded_audio)
            
            duration = len(self.recorded_audio) / self.sample_rate
            self.update_status(f"Recorded {duration:.1f} seconds", "green")
            
            self.record_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)
            self.playback_audio_btn.config(state=tk.NORMAL)
            self.process_btn.config(state=tk.NORMAL)
        else:
            self.update_status("No audio recorded", "red")
            self.record_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)
    
    def play_recorded_audio(self):
        """Play back the recorded audio."""
        if self.recorded_audio is None:
            messagebox.showwarning("No Audio", "Please record audio first!")
            return
        
        self.update_status("Playing your hum...", "purple")
        threading.Thread(target=self._play_audio_thread).start()
    
    def _play_audio_thread(self):
        """Background thread to play recorded audio."""
        try:
            sd.play(self.recorded_audio, self.sample_rate)
            sd.wait()
            self.root.after(0, lambda: self.update_status("Playback finished", "green"))
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Playback Error", str(e)))
    
    def process_audio(self):
        """Process recorded audio and convert to MIDI."""
        if self.recorded_audio is None:
            messagebox.showwarning("No Audio", "Please record audio first!")
            return
        
        self.update_status("Processing audio with AI...", "orange")
        self.process_btn.config(state=tk.DISABLED)
        
        threading.Thread(target=self._process_audio_thread).start()
    
    def _process_audio_thread(self):
        """Background thread for audio processing."""
        try:
            time, frequency, confidence, activation = extract_pitch(
                self.recorded_audio,
                self.sample_rate
            )
            
            self.cached_time = time
            self.cached_frequency = frequency
            self.cached_confidence = confidence
            
            voicing_threshold = self.voicing_var.get()
            pitch_change_threshold = self.pitch_change_var.get()
            min_note_seconds = self.min_note_var.get() / 1000.0
            smoothing_kernel = self.smoothing_var.get()
            outlier_threshold = self.outlier_var.get()
            
            notes = contour_to_notes(
                time, frequency, confidence,
                voicing_threshold=voicing_threshold,
                min_note_seconds=min_note_seconds,
                pitch_change_threshold=pitch_change_threshold,
                smoothing_kernel=smoothing_kernel,
                outlier_threshold=outlier_threshold
            )
            
            if not notes:
                self.root.after(0, lambda: self.update_status("No notes detected - try adjusting settings", "red"))
                self.root.after(0, lambda: self.process_btn.config(state=tk.NORMAL))
                self.root.after(0, lambda: self.reprocess_btn.config(state=tk.NORMAL))
                return
            
            octave_shift = self.octave_var.get()
            if octave_shift != 0:
                notes = [(s, e, p + (octave_shift * 12)) for (s, e, p) in notes]
            
            instrument_name = self.instrument_var.get()
            program = INSTRUMENTS[instrument_name]
            
            self.current_notes = list(notes)
            
            temp_path = Path("temp_melody.mid")
            write_midi(notes, program, str(temp_path))
            self.current_midi_path = temp_path
            
            self.root.after(0, lambda: self.update_status(f"Melody created! ({len(notes)} notes)", "green"))
            self.root.after(0, lambda: self.play_btn.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.save_btn.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.edit_btn.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.process_btn.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.reprocess_btn.config(state=tk.NORMAL))
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Processing Error", str(e)))
            self.root.after(0, lambda: self.process_btn.config(state=tk.NORMAL))
    
    def reprocess_audio(self):
        """Re-process with new settings using cached CREPE data."""
        if self.cached_time is None:
            messagebox.showwarning("No Data", "Please process audio first!")
            return
        
        self.update_status("Re-processing with new settings...", "orange")
        threading.Thread(target=self._reprocess_audio_thread).start()
    
    def _reprocess_audio_thread(self):
        """Background thread for quick re-processing."""
        try:
            voicing_threshold = self.voicing_var.get()
            pitch_change_threshold = self.pitch_change_var.get()
            min_note_seconds = self.min_note_var.get() / 1000.0
            smoothing_kernel = self.smoothing_var.get()
            outlier_threshold = self.outlier_var.get()
            
            notes = contour_to_notes(
                self.cached_time, 
                self.cached_frequency, 
                self.cached_confidence,
                voicing_threshold=voicing_threshold,
                min_note_seconds=min_note_seconds,
                pitch_change_threshold=pitch_change_threshold,
                smoothing_kernel=smoothing_kernel,
                outlier_threshold=outlier_threshold
            )
            
            if not notes:
                self.root.after(0, lambda: self.update_status("No notes detected - try different settings", "red"))
                return
            
            octave_shift = self.octave_var.get()
            if octave_shift != 0:
                notes = [(s, e, p + (octave_shift * 12)) for (s, e, p) in notes]
            
            instrument_name = self.instrument_var.get()
            program = INSTRUMENTS[instrument_name]
            
            self.current_notes = list(notes)
            
            temp_path = Path("temp_melody.mid")
            write_midi(notes, program, str(temp_path))
            self.current_midi_path = temp_path
            
            octave_str = f" Oct:{octave_shift:+d}" if octave_shift != 0 else ""
            settings_str = f"V:{voicing_threshold:.2f} P:{pitch_change_threshold:.1f} M:{int(min_note_seconds*1000)}ms{octave_str}"
            self.root.after(0, lambda: self.update_status(f"{len(notes)} notes | {settings_str}", "green"))
            self.root.after(0, lambda: self.play_btn.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.save_btn.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.edit_btn.config(state=tk.NORMAL))
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Processing Error", str(e)))
    
    def open_piano_roll(self):
        """Open the piano roll editor."""
        if not self.current_notes:
            messagebox.showwarning("No Notes", "Please process audio first!")
            return
        
        instrument_name = self.instrument_var.get()
        program = INSTRUMENTS[instrument_name]
        
        PianoRollEditor(
            self.root,
            self.current_notes,
            instrument_program=program,
            on_save_callback=self.on_notes_edited
        )
    
    def on_notes_edited(self, edited_notes):
        """Callback when notes are edited in piano roll."""
        self.current_notes = list(edited_notes)
        
        instrument_name = self.instrument_var.get()
        program = INSTRUMENTS[instrument_name]
        
        temp_path = Path("temp_melody.mid")
        write_midi(edited_notes, program, str(temp_path))
        self.current_midi_path = temp_path
        
        self.update_status(f"Notes updated! ({len(edited_notes)} notes)", "green")
    
    def play_melody(self):
        """Play the generated MIDI file."""
        if self.current_midi_path is None or not self.current_midi_path.exists():
            messagebox.showwarning("No Melody", "Please process audio first!")
            return
        
        try:
            pygame.mixer.music.load(str(self.current_midi_path))
            pygame.mixer.music.play()
            self.update_status("Playing melody...", "blue")
            self.check_playback()
        except Exception as e:
            messagebox.showerror("Playback Error", str(e))
    
    def check_playback(self):
        """Check if MIDI is still playing."""
        if pygame.mixer.music.get_busy():
            self.root.after(100, self.check_playback)
        else:
            self.update_status("Playback finished", "green")
    
    def save_midi(self):
        """Save MIDI file to user-selected location."""
        if self.current_midi_path is None or not self.current_midi_path.exists():
            messagebox.showwarning("No Melody", "Please process audio first!")
            return
        
        file_path = filedialog.asksaveasfilename(
            defaultextension=".mid",
            filetypes=[("MIDI files", "*.mid"), ("All files", "*.*")],
            initialfile="my_melody.mid"
        )
        
        if file_path:
            try:
                import shutil
                shutil.copy(str(self.current_midi_path), file_path)
                self.update_status(f"Saved to {Path(file_path).name}", "green")
                messagebox.showinfo("Success", f"MIDI file saved to:\n{file_path}")
            except Exception as e:
                messagebox.showerror("Save Error", str(e))
    
    def on_closing(self):
        """Clean up before closing."""
        pygame.mixer.music.stop()
        pygame.mixer.quit()
        
        if self.current_midi_path and self.current_midi_path.exists():
            try:
                self.current_midi_path.unlink()
            except:
                pass
        
        self.root.destroy()


def main():
    """Launch the GUI application."""
    root = tk.Tk()
    app = Hum2MelodyGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()
