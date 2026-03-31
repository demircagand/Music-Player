import os
import threading
import customtkinter as ctk
import yt_dlp
from library import add_to_library
from settings import THEMES, get_saved_theme

DEFAULT_THEME = THEMES.get(get_saved_theme(), THEMES["pink"])
BG_COLOR      = DEFAULT_THEME["bg"]
BORDER_COLOR  = DEFAULT_THEME.get("border", DEFAULT_THEME["button"])
TITLE_TEXT_COLOR = DEFAULT_THEME["text"]
INPUT_PLACEHOLDER_COLOR = DEFAULT_THEME["input_text"]
STATUS_TEXT_COLOR = DEFAULT_THEME.get("status_text", DEFAULT_THEME["text"])

# Files are saved in the library/ directory under the project folder
LIBRARY_DIR = os.path.join(os.path.dirname(__file__), "library")
os.makedirs(LIBRARY_DIR, exist_ok=True)


class DownloadPage(ctk.CTkFrame):
    """Content page of the Download tab."""

    def __init__(self, parent, on_download_complete=None, **kwargs):
        """
        on_download_complete: callback when download finishes (to refresh Library page)
        """
        super().__init__(parent, fg_color=BG_COLOR, corner_radius=0, **kwargs)
        self.on_download_complete = on_download_complete
        self.theme = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(4, weight=1)

        # ── Title ─────────────────────────────────────────────────────
        self.title_label = ctk.CTkLabel(
            self,
            text="Download Music",
            font=ctk.CTkFont(family="Segoe UI", size=30, weight="bold"),
            text_color=TITLE_TEXT_COLOR,
        )
        self.title_label.grid(row=0, column=0, pady=(50, 30))

        # ── URL Input Box ─────────────────────────────────────────────
        self.url_entry = ctk.CTkEntry(
            self,
            placeholder_text="Please enter music URL",
            placeholder_text_color="#e8a0a0",
            width=420,
            height=48,
            corner_radius=12,
            border_width=2,
            border_color=BORDER_COLOR,
            fg_color="#fff0ef",
            text_color="#5a1010",
            font=ctk.CTkFont(family="Segoe UI", size=14),
        )
        self.url_entry.grid(row=1, column=0, padx=40, pady=(0, 16))

        # ── Download Button ───────────────────────────────────────────
        self.download_btn = ctk.CTkButton(
            self,
            text="Download",
            width=180,
            height=44,
            corner_radius=12,
            fg_color=DEFAULT_THEME["button"],
            hover_color=DEFAULT_THEME["button_hover"],
            text_color=DEFAULT_THEME.get("button_text", DEFAULT_THEME["text"]),
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            command=self._start_download,
        )
        self.download_btn.grid(row=2, column=0, pady=(0, 20))

        # ── Progress Bar ──────────────────────────────────────────────
        self.progress_bar = ctk.CTkProgressBar(
            self,
            width=420,
            height=12,
            corner_radius=6,
            fg_color=DEFAULT_THEME.get("progress_bg", DEFAULT_THEME["card"]),
            progress_color=DEFAULT_THEME.get("progress_fg", DEFAULT_THEME["button"]),
        )
        self.progress_bar.set(0)
        self.progress_bar.grid(row=3, column=0, padx=40, pady=(0, 10))
        self.progress_bar.grid_remove()

        # ── Status Label ──────────────────────────────────────────────
        self.status_label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=STATUS_TEXT_COLOR,
            wraplength=400,
        )
        self.status_label.grid(row=4, column=0, padx=40, sticky="n")

    # ── Download Logic ────────────────────────────────────────────
    def update_theme(self, theme: dict):
        self.configure(fg_color=theme["bg"])
        self.title_label.configure(text_color=theme["text"])
        self.url_entry.configure(
            fg_color=theme["input_bg"],
            text_color=theme["input_text"],
            border_color=theme["input_border"],
            placeholder_text_color=theme["input_text"],
        )
        self.download_btn.configure(
            fg_color=theme["button"],
            hover_color=theme["button_hover"],
            text_color=theme.get("button_text", theme["text"]),
        )
        self.progress_bar.configure(
            fg_color=theme.get("progress_bg", theme["card"]),
            progress_color=theme.get("progress_fg", theme["button"]),
        )
        self.status_label.configure(text_color=theme.get("status_text", theme["text"]))

    def _start_download(self):
        url = self.url_entry.get().strip()
        if not url:
            self._set_status("Please enter a URL.", error=True)
            return

        self.download_btn.configure(state="disabled", text="Downloading...")
        self.progress_bar.grid()
        self.progress_bar.set(0)
        self._set_status("Fetching music info...")

        thread = threading.Thread(target=self._download_worker, args=(url,), daemon=True)
        thread.start()

    def _download_worker(self, url: str):
        video_title = [None]  # mutable container

        def progress_hook(d):
            if d["status"] == "downloading":
                total      = d.get("total_bytes") or d.get("total_bytes_estimate", 0)
                downloaded = d.get("downloaded_bytes", 0)
                if total:
                    pct = downloaded / total
                    self.after(0, self.progress_bar.set, pct)
                    self.after(0, self._set_status, f"Downloading... {pct*100:.1f}%")
            elif d["status"] == "finished":
                # We get the title info from here
                info = d.get("info_dict", {})
                video_title[0] = info.get("title") or info.get("id") or "Unknown"
                self.after(0, self.progress_bar.set, 1.0)

        ydl_opts = {
            "outtmpl": os.path.join(LIBRARY_DIR, "%(title)s.%(ext)s"),
            "progress_hooks": [progress_hook],
            "noplaylist": True,
            "format": "bestaudio/best",  # downloads the best audio format
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ],
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                if video_title[0] is None:
                    video_title[0] = info.get("title") or info.get("id") or "Unknown"

            duration_seconds = info.get("duration") or 180
            add_to_library(name=video_title[0], url=url, duration_seconds=duration_seconds)
            self.after(0, self._on_success, video_title[0])
        except Exception as exc:
            self.after(0, self._on_error, str(exc))

    def _on_success(self, title: str):
        self._set_status(f"Download complete: {title}")
        self.download_btn.configure(state="normal", text="Download")
        self.url_entry.delete(0, "end")
        # Refresh the Library page
        if self.on_download_complete:
            self.on_download_complete()

    def _on_error(self, msg: str):
        self._set_status(f"Error: {msg}", error=True)
        self.download_btn.configure(state="normal", text="Download")
        self.progress_bar.set(0)

    def _set_status(self, text: str, error: bool = False):
        if self.theme:
            color = self.theme.get("status_text", self.theme["text"])
        else:
            color = STATUS_TEXT_COLOR if not error else "#c0504d"
        self.status_label.configure(text=text, text_color=color)

    def get_url(self) -> str:
        return self.url_entry.get().strip()
