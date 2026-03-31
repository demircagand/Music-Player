import os
import re
import shutil
import pygame
import tkinter as tk
import customtkinter as ctk
from download import DownloadPage
from library import LibraryPage, LIBRARY_DIR, load_library
from settings import THEMES, build_settings_page, apply_theme, get_saved_theme, get_saved_volume, save_volume

# Theme settings
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

class PlaybackBar(ctk.CTkFrame):
    def __init__(self, parent, on_prev, on_play_pause, on_next, on_seek=None, on_volume_change=None, initial_volume=1.0, **kwargs):
        super().__init__(parent, fg_color=DEFAULT_THEME["playback_bg"], corner_radius=0, **kwargs)
        self.on_volume_change = on_volume_change
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(2, weight=0)
        self.grid_columnconfigure(3, weight=0)
        self.grid_columnconfigure(4, weight=0)

        self.controls_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.controls_frame.grid(row=0, column=0, columnspan=5, pady=(10, 4), sticky="ew")
        self.controls_frame.grid_columnconfigure(0, weight=1)
        self.controls_frame.grid_columnconfigure(1, weight=0)
        self.controls_frame.grid_columnconfigure(2, weight=0)
        self.controls_frame.grid_columnconfigure(3, weight=0)
        self.controls_frame.grid_columnconfigure(4, weight=1)

        self.btn_prev = ctk.CTkButton(
            self.controls_frame,
            text="|◀",
            width=48,
            height=48,
            corner_radius=24,
            fg_color=DEFAULT_THEME.get("button", DEFAULT_THEME["border"]),
            hover_color=DEFAULT_THEME["button_hover"],
            text_color=DEFAULT_THEME.get("button_text", DEFAULT_THEME["text"]),
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            command=on_prev,
            border_width=0,
        )
        self.btn_prev.grid(row=0, column=1, padx=(0, 8))

        self.btn_play = ctk.CTkButton(
            self.controls_frame,
            text="▶",
            width=48,
            height=48,
            corner_radius=24,
            fg_color=DEFAULT_THEME.get("button", DEFAULT_THEME["border"]),
            hover_color=DEFAULT_THEME["button_hover"],
            text_color=DEFAULT_THEME.get("button_text", DEFAULT_THEME["text"]),
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            command=on_play_pause,
            border_width=0,
        )
        self.btn_play.grid(row=0, column=2, padx=4)

        self.btn_next = ctk.CTkButton(
            self.controls_frame,
            text="▶|",
            width=48,
            height=48,
            corner_radius=24,
            fg_color=DEFAULT_THEME.get("button", DEFAULT_THEME["border"]),
            hover_color=DEFAULT_THEME["button_hover"],
            text_color=DEFAULT_THEME.get("button_text", DEFAULT_THEME["text"]),
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            command=on_next,
            border_width=0,
        )
        self.btn_next.grid(row=0, column=3, padx=(8, 0))

        self.elapsed_label = ctk.CTkLabel(
            self,
            text="00:00",
            font=ctk.CTkFont(family="Segoe UI", size=14),
            text_color=DEFAULT_THEME["text"],
            anchor="w",
        )
        self.elapsed_label.grid(row=1, column=0, sticky="w", padx=(20, 8), pady=(0, 12))

        self.progress_line_color = DEFAULT_THEME.get("progress_fg", DEFAULT_THEME["border"])
        self.progress_circle_color = DEFAULT_THEME.get("button", DEFAULT_THEME["border"])
        self.progress_canvas = tk.Canvas(
            self,
            height=24,
            bg=self.cget("fg_color"),
            highlightthickness=0,
        )
        self.progress_canvas.grid(row=1, column=1, sticky="ew", padx=(0, 8), pady=(0, 12))
        self.progress_canvas.bind("<Configure>", lambda event: self._draw_progress(self.progress))
        self.progress_canvas.bind("<Button-1>", self._on_progress_seek)
        self.progress_canvas.bind("<B1-Motion>", self._on_progress_seek)

        self.remaining_label = ctk.CTkLabel(
            self,
            text="00:00",
            font=ctk.CTkFont(family="Segoe UI", size=14),
            text_color=DEFAULT_THEME["text"],
            anchor="e",
        )
        self.remaining_label.grid(row=1, column=2, sticky="e", padx=(0, 20), pady=(0, 12))

        self.track_label = ctk.CTkLabel(
            self,
            text="No track selected",
            font=ctk.CTkFont(family="Segoe UI", size=14),
            text_color=DEFAULT_THEME["text"],
            anchor="w",
        )
        self.track_label.grid(row=2, column=0, columnspan=2, sticky="w", padx=(20, 8), pady=(0, 12))

        self.volume = max(0.0, min(1.0, float(initial_volume)))

        self.volume_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.volume_frame.grid(row=2, column=2, sticky="e", padx=(0, 20), pady=(0, 12))

        self.volume_label = ctk.CTkLabel(
            self.volume_frame,
            text=f"{int(self.volume * 100)}%",
            font=ctk.CTkFont(family="Segoe UI", size=14),
            text_color=DEFAULT_THEME["text"],
        )
        self.volume_label.pack(side="left", padx=(0, 8))

        self.volume_canvas = tk.Canvas(
            self.volume_frame,
            width=80,
            height=24,
            bg=self.cget("fg_color"),
            highlightthickness=0,
        )
        self.volume_canvas.pack(side="left")
        self.volume_canvas.bind("<Configure>", lambda event: self._draw_volume(self.volume))
        self.volume_canvas.bind("<Button-1>", self._on_volume_seek)
        self.volume_canvas.bind("<B1-Motion>", self._on_volume_seek)

        self.progress = 0.0
        self.on_seek = on_seek
        self._draw_progress(0.0)
        self._draw_volume(self.volume)

    def _draw_progress(self, progress: float) -> None:
        self.progress_canvas.delete("all")
        width = max(self.progress_canvas.winfo_width(), 240)
        y = 12
        left = 10
        right = width - 10
        self.progress_canvas.create_line(left, y, right, y, fill=self.progress_line_color, width=4, capstyle="round")
        x = left + max(0, min(progress, 1.0)) * (right - left)
        self.progress_canvas.create_oval(x - 8, y - 8, x + 8, y + 8, fill=self.progress_circle_color, outline="")

    def _on_progress_seek(self, event):
        width = max(self.progress_canvas.winfo_width(), 240)
        left = 10
        right = width - 10
        x = min(max(event.x, left), right)
        progress = 0.0
        if right > left:
            progress = (x - left) / (right - left)
        self.progress = progress
        self._draw_progress(progress)
        if self.on_seek:
            self.on_seek(progress)

    def _draw_volume(self, volume: float) -> None:
        self.volume_canvas.delete("all")
        width = max(self.volume_canvas.winfo_width(), 80)
        y = 12
        left = 10
        right = width - 10
        self.volume_canvas.create_line(left, y, right, y, fill=self.progress_line_color, width=4, capstyle="round")
        x = left + max(0, min(volume, 1.0)) * (right - left)
        self.volume_canvas.create_oval(x - 8, y - 8, x + 8, y + 8, fill=self.progress_circle_color, outline="")

    def _on_volume_seek(self, event):
        width = max(self.volume_canvas.winfo_width(), 80)
        left = 10
        right = width - 10
        x = min(max(event.x, left), right)
        volume = 0.0
        if right > left:
            volume = (x - left) / (right - left)
        self.volume = volume
        self._draw_volume(volume)
        self.volume_label.configure(text=f"{int(volume * 100)}%")
        if self.on_volume_change:
            self.on_volume_change(volume)

    def update_state(self, track_name: str, progress: float, elapsed: str, remaining: str, playing: bool) -> None:
        self.track_label.configure(text=track_name)
        self.elapsed_label.configure(text=elapsed)
        self.remaining_label.configure(text=remaining)
        self.progress = progress
        self.btn_play.configure(text="▮▮" if playing else "▶")
        self._draw_progress(progress)

    def update_theme(self, theme):
        self.configure(fg_color=theme.get("playback_bg", theme["card"]))
        self.progress_canvas.configure(bg=theme.get("playback_bg", theme["card"]))
        self.track_label.configure(text_color=theme["text"])
        self.elapsed_label.configure(text_color=theme["text"])
        button_color = theme.get("button", theme["border"])
        button_hover = theme.get("button_hover", theme["border"])
        common_text = theme.get("button_text", theme["text"])
        self.btn_prev.configure(fg_color=button_color, hover_color=button_hover, text_color=common_text)
        self.btn_play.configure(fg_color=button_color, hover_color=button_hover, text_color=common_text)
        self.btn_next.configure(fg_color=button_color, hover_color=button_hover, text_color=common_text)
        self.progress_line_color = theme.get("progress_fg", theme["border"])
        self.progress_circle_color = theme.get("button", theme.get("border"))
        self._draw_progress(self.progress)
        if hasattr(self, "volume_canvas"):
            self.volume_canvas.configure(bg=theme.get("playback_bg", theme["card"]))
        if hasattr(self, "volume_label"):
            self.volume_label.configure(text_color=theme["text"])
        if hasattr(self, "volume"):
            self._draw_volume(self.volume)

# Colors
DEFAULT_THEME = THEMES.get(get_saved_theme(), THEMES["pink"])
SIDEBAR_COLOR = DEFAULT_THEME["sidebar"]
BG_COLOR = DEFAULT_THEME["bg"]
BTN_HOVER_COLOR = DEFAULT_THEME.get("button_hover", DEFAULT_THEME["border"])
BTN_TEXT_COLOR = DEFAULT_THEME.get("button_text", DEFAULT_THEME["text"])
BTN_FG_COLOR = DEFAULT_THEME.get("button", DEFAULT_THEME["border"])

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Music Downloader")
        self.geometry("900x600")
        self.minsize(700, 450)
        self.configure(fg_color=BG_COLOR)

        # Main grid configuration
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ── Left Sidebar ─────────────────────────────────────────────
        self.sidebar = ctk.CTkFrame(
            self,
            width=200,
            corner_radius=0,
            fg_color=SIDEBAR_COLOR,
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(5, weight=1)  # for spacing
        self.sidebar.grid_propagate(False)

        # Logo / Title
        self.logo_label = ctk.CTkLabel(
            self.sidebar,
            text="Music Platform",
            font=ctk.CTkFont(family="Segoe UI", size=26, weight="bold"),
            text_color="#ffffff",
            justify="center",
            wraplength=160,
        )
        self.logo_label.grid(row=0, column=0, padx=20, pady=(30, 20))

        # Separator line
        self.separator = ctk.CTkFrame(
            self.sidebar, height=2, fg_color=DEFAULT_THEME.get("border", DEFAULT_THEME["button"]), corner_radius=2
        )
        self.separator.grid(row=1, column=0, padx=15, pady=(0, 15), sticky="ew")

        # ── Sidebar Buttons ───────────────────────────────────────────
        btn_style = dict(
            width=170,
            height=45,
            corner_radius=12,
            fg_color="transparent",
            hover_color=BTN_HOVER_COLOR,
            text_color=BTN_TEXT_COLOR,
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            anchor="w",
        )

        self.btn_download = ctk.CTkButton(
            self.sidebar,
            text="  Download",
            command=self.on_download,
            **btn_style,
        )
        self.btn_download.grid(row=2, column=0, padx=15, pady=6)

        self.btn_library = ctk.CTkButton(
            self.sidebar,
            text="  Library",
            command=self.on_library,
            **btn_style,
        )
        self.btn_library.grid(row=3, column=0, padx=15, pady=6)

        self.btn_settings = ctk.CTkButton(
            self.sidebar,
            text="  Settings",
            command=self.on_settings,
            **btn_style,
        )
        self.btn_settings.grid(row=4, column=0, padx=15, pady=6)

        self.btn_github = ctk.CTkButton(
            self.sidebar,
            text="  Github",
            command=self.on_github,
            **btn_style,
        )
        self.btn_github.grid(row=5, column=0, padx=15, pady=6, sticky="n")

        # ── Right Main Content Area (page container) ─────────────────
        self.content_area = ctk.CTkFrame(
            self,
            corner_radius=0,
            fg_color=BG_COLOR,
        )
        self.content_area.grid(row=0, column=1, sticky="nsew")
        self.content_area.grid_rowconfigure(0, weight=1)
        self.content_area.grid_columnconfigure(0, weight=1)

        self.grid_rowconfigure(1, weight=0)

        # ── Pages ─────────────────────────────────────────────────────
        self.current_theme = get_saved_theme()
        self._build_download_page()
        self._build_library_page()
        self._build_settings_page()

        self.current_track_index = None
        self.playback_position = 0
        self.playing = False
        self.current_track_duration = 180
        self.playback_after_id = None
        self.volume_save_timer = None
        pygame.mixer.init()

        initial_vol = get_saved_volume()
        pygame.mixer.music.set_volume(initial_vol)

        self.playback_bar = PlaybackBar(
            self,
            on_prev=self._on_previous_track,
            on_play_pause=self._toggle_play_pause,
            on_next=self._on_next_track,
            on_seek=self._on_seek,
            on_volume_change=self._on_volume_change,
            initial_volume=initial_vol,
        )
        self.playback_bar.grid(row=1, column=0, columnspan=2, sticky="ew")

        self._apply_theme(self.current_theme)
        self._ensure_track_loaded()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.bind_all("<space>", self._on_space_press)

        # Initially no page is visible
        self.current_page = None

    # ── Page build helpers ────────────────────────────────────────
    def _build_download_page(self):
        """Download tab page."""
        self.download_page = DownloadPage(
            self.content_area,
            on_download_complete=self._on_download_complete,
        )
        self.download_page.grid(row=0, column=0, sticky="nsew")
        self.download_page.grid_remove()

    def _build_library_page(self):
        """Library tab page."""
        self.library_page = LibraryPage(self.content_area, on_select=self._on_library_selection)
        self.library_page.grid(row=0, column=0, sticky="nsew")
        self.library_page.grid_remove()

    def _build_settings_page(self):
        """Settings tab page."""
        self.settings_page = build_settings_page(self, self.content_area)

    def _apply_theme(self, theme_key: str):
        apply_theme(self, theme_key)

    def _on_library_selection(self, index: int):
        self.current_track_index = index
        self.playback_position = 0
        self._ensure_track_loaded()
        if self.playing:
            self._start_audio_playback()

    def _ensure_track_loaded(self):
        entries = load_library()
        if not entries:
            self.current_track_index = None
            self.playback_position = 0
            self.current_track_duration = 180
            self._stop_audio_playback()
            self.playback_bar.update_state("No track selected", 0.0, "00:00", "00:00", False)
            return

        if self.current_track_index is None or self.current_track_index >= len(entries):
            self.current_track_index = 0
            self.playback_position = 0

        entry = entries[self.current_track_index]
        self.current_track_duration = int(entry.get("duration_seconds", 180)) or 180
        elapsed = self._format_time(self.playback_position)
        remaining = self._format_time(max(0, self.current_track_duration - self.playback_position))
        progress = min(1.0, self.playback_position / self.current_track_duration if self.current_track_duration else 0.0)
        name = entry.get("name", "Untitled")
        self.playback_bar.update_state(name, progress, elapsed, remaining, self.playing)

    def _format_time(self, seconds: int) -> str:
        seconds = max(0, int(seconds))
        minutes = seconds // 60
        secs = seconds % 60
        return f"{minutes}:{secs:02d}"

    def _find_audio_file_in_library(self, name: str):
        if not os.path.exists(LIBRARY_DIR):
            return None

        clean_name = re.sub(r"[^\w\s-]", "", name).strip().lower()
        for file in os.listdir(LIBRARY_DIR):
            if file == "library_data.json":
                continue
            candidate = os.path.splitext(file)[0]
            clean_file = re.sub(r"[^\w\s-]", "", candidate).strip().lower()
            if clean_name == clean_file or clean_name in clean_file or clean_file in clean_name:
                return os.path.join(LIBRARY_DIR, file)
        return None

    def _start_audio_playback(self):
        entries = load_library()
        if self.current_track_index is None or not entries:
            return

        entry = entries[self.current_track_index]
        track_file = self._find_audio_file_in_library(entry.get("name", ""))
        if not track_file or not os.path.exists(track_file):
            return

        self._stop_audio_playback()
        try:
            pygame.mixer.music.load(track_file)
            pygame.mixer.music.set_volume(self.playback_bar.volume)
            pygame.mixer.music.play(start=self.playback_position)
        except Exception as e:
            print(f"Playback error: {e}")

    def _stop_audio_playback(self):
        try:
            pygame.mixer.music.stop()
            pygame.mixer.music.unload()
        except Exception:
            pass

    def _ensure_audio_playback(self):
        if self.playing:
            self._start_audio_playback()
        else:
            self._stop_audio_playback()

    def _start_playback_timer(self):
        if self.playback_after_id is not None:
            self.after_cancel(self.playback_after_id)

        self.playback_after_id = self.after(1000, self._playback_tick)

    def _stop_playback_timer(self):
        if self.playback_after_id is not None:
            self.after_cancel(self.playback_after_id)
            self.playback_after_id = None

    def _playback_tick(self):
        if not self.playing or self.current_track_index is None:
            return

        self.playback_position += 1
        if self.playback_position >= self.current_track_duration:
            self._on_next_track()
            return

        self._ensure_track_loaded()
        self.playback_after_id = self.after(1000, self._playback_tick)

    def _on_previous_track(self):
        entries = load_library()
        if not entries or self.current_track_index is None:
            return

        if self.playback_position > 30:
            self.playback_position = 0
        else:
            self.current_track_index = (self.current_track_index - 1) % len(entries)
            self.playback_position = 0

        self._ensure_track_loaded()
        if self.playing:
            self._start_playback_timer()
            self._start_audio_playback()

    def _toggle_play_pause(self):
        entries = load_library()
        if not entries:
            return

        if self.current_track_index is None:
            self.current_track_index = 0
            self.playback_position = 0

        self.playing = not self.playing
        if self.playing:
            self._start_playback_timer()
            self._start_audio_playback()
        else:
            self._stop_playback_timer()
            self._stop_audio_playback()

        self._ensure_track_loaded()

    def _on_next_track(self):
        entries = load_library()
        if not entries:
            return

        if self.current_track_index is None:
            self.current_track_index = 0

        self.current_track_index = (self.current_track_index + 1) % len(entries)
        self.playback_position = 0
        self._ensure_track_loaded()
        if self.playing:
            self._start_playback_timer()
            self._start_audio_playback()

    def _on_close(self):
        self._stop_playback_timer()
        self._stop_audio_playback()
        self.destroy()

    def _on_seek(self, progress: float):
        entries = load_library()
        if not entries or self.current_track_index is None:
            return

        self.playback_position = int(progress * self.current_track_duration)
        self._ensure_track_loaded()
        if self.playing:
            self._start_audio_playback()

    def _on_volume_change(self, volume: float):
        try:
            pygame.mixer.music.set_volume(volume)
        except Exception:
            pass
            
        if self.volume_save_timer is not None:
            self.after_cancel(self.volume_save_timer)
        self.volume_save_timer = self.after(500, lambda: save_volume(volume))

    def _on_space_press(self, event=None):
        self._toggle_play_pause()

    def _show_page(self, page):
        """Hide current page, show new page."""
        if self.current_page is not None:
            self.current_page.grid_remove()
        page.grid()
        self.current_page = page

    # ── Button actions ────────────────────────────────────────────
    def _on_download_complete(self):
        """Refresh Library page when download completes."""
        self.library_page.refresh()
        self._ensure_track_loaded()

    def on_download(self):
        self._show_page(self.download_page)

    def on_library(self):
        self.library_page.refresh()
        self._show_page(self.library_page)

    def on_settings(self):
        self._show_page(self.settings_page)

    def on_github(self):
        import webbrowser
        webbrowser.open("https://github.com/demircagand")


if __name__ == "__main__":
    app = App()
    app.mainloop()