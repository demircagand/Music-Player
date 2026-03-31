import json
import os
import shutil
import re
import customtkinter as ctk
from datetime import datetime
from settings import THEMES, get_saved_theme

DEFAULT_THEME = THEMES.get(get_saved_theme(), THEMES["pink"])
BG_COLOR      = DEFAULT_THEME["bg"]
HEADER_COLOR  = DEFAULT_THEME.get("header", DEFAULT_THEME["border"])
ROW_COLOR     = DEFAULT_THEME.get("row_bg", DEFAULT_THEME["card"])
ROW_ALT_COLOR = DEFAULT_THEME.get("row_alt", DEFAULT_THEME["row_bg"])
ROW_SEL_COLOR = DEFAULT_THEME.get("row_sel", DEFAULT_THEME["button"])
TEXT_DARK     = DEFAULT_THEME["text"]
TEXT_LIGHT    = DEFAULT_THEME.get("button_text", "#ffffff")

# Persistent library data file
LIBRARY_FILE = os.path.join(os.path.dirname(__file__), "library_data.json")
LIBRARY_DIR  = os.path.join(os.path.dirname(__file__), "library")
DOWNLOADS_DIR = os.path.join(os.path.expanduser("~"), "Downloads")

def load_library() -> list:
    """Loads the library list from the JSON file."""
    if not os.path.exists(LIBRARY_FILE):
        return []
    try:
        with open(LIBRARY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def save_library(entries: list) -> None:
    """Saves the library list to the JSON file."""
    with open(LIBRARY_FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)

def add_to_library(name: str, url: str, duration_seconds: int = 180) -> None:
    """Adds and saves a new record."""
    entries = load_library()
    entries.append({
        "name": name,
        "url": url,
        "date_added": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "duration_seconds": int(duration_seconds) if duration_seconds else 180,
    })
    save_library(entries)

def clear_all_musics() -> None:
    """Deletes all records and downloaded files from the library."""
    save_library([])
    if os.path.exists(LIBRARY_DIR):
        for file in os.listdir(LIBRARY_DIR):
            if file != "library_data.json":
                try:
                    os.remove(os.path.join(LIBRARY_DIR, file))
                except Exception as e:
                    print(f"Error removing file {file}: {e}")

class LibraryPage(ctk.CTkFrame):
    """Content page of the Library tab."""

    COL_WIDTHS = [280, 280, 160]
    COL_HEADERS = ["Name", "URL", "Date Added"]

    def __init__(self, parent, on_select=None, **kwargs):
        super().__init__(parent, fg_color=BG_COLOR, corner_radius=0, **kwargs)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.selected_index = None
        self.row_frames = []
        self.on_select = on_select
        self.theme = None

        # ── Title ─────────────────────────────────────────────────────
        self.title_frame = ctk.CTkFrame(self, fg_color=BG_COLOR, corner_radius=0)
        self.title_frame.grid(row=0, column=0, sticky="ew", padx=30, pady=(40, 16))
        self.title_frame.grid_columnconfigure(0, weight=1)

        self.title_label = ctk.CTkLabel(
            self.title_frame,
            text="Library",
            font=ctk.CTkFont(family="Segoe UI", size=30, weight="bold"),
            text_color=TEXT_DARK,
        )
        self.title_label.grid(row=0, column=0, sticky="w")

        self.btn_download = ctk.CTkButton(
            self.title_frame,
            text="Download",
            width=120,
            height=36,
            corner_radius=8,
            fg_color=DEFAULT_THEME["button"],
            hover_color=DEFAULT_THEME["button_hover"],
            text_color=TEXT_LIGHT,
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            command=self._on_download_click,
            state="disabled"
        )
        self.btn_download.grid(row=0, column=1, padx=(10, 5), sticky="e")

        self.btn_delete = ctk.CTkButton(
            self.title_frame,
            text="Delete",
            width=120,
            height=36,
            corner_radius=8,
            fg_color=DEFAULT_THEME.get("button", DEFAULT_THEME["border"]),
            hover_color=DEFAULT_THEME.get("button_hover", DEFAULT_THEME["border"]),
            text_color=TEXT_LIGHT,
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            command=self._on_delete_click,
            state="disabled"
        )
        self.btn_delete.grid(row=0, column=2, padx=(5, 0), sticky="e")

        # ── Table container ───────────────────────────────────────────
        self.table_wrapper = ctk.CTkFrame(self, fg_color=BG_COLOR, corner_radius=0)
        self.table_wrapper.grid(row=1, column=0, sticky="nsew", padx=30, pady=(0, 16))
        self.table_wrapper.grid_columnconfigure(0, weight=1)
        self.table_wrapper.grid_rowconfigure(1, weight=1)

        # Header row
        self.header_frame = ctk.CTkFrame(
            self.table_wrapper, fg_color=HEADER_COLOR, corner_radius=10, height=44
        )
        self.header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 4))
        self.header_frame.grid_propagate(False)

        for col, (label, width) in enumerate(zip(self.COL_HEADERS, self.COL_WIDTHS)):
            self.header_frame.grid_columnconfigure(col, minsize=width, weight=1)
            ctk.CTkLabel(
                self.header_frame,
                text=label,
                font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                text_color=TEXT_LIGHT,
                anchor="w",
            ).grid(row=0, column=col, padx=(16, 8), pady=6, sticky="w")

        # Scrollable row area
        self.scroll_frame = ctk.CTkScrollableFrame(
            self.table_wrapper,
            fg_color=BG_COLOR,
            corner_radius=8,
        )
        self.scroll_frame.grid(row=1, column=0, sticky="nsew")
        for col, width in enumerate(self.COL_WIDTHS):
            self.scroll_frame.grid_columnconfigure(col, minsize=width, weight=1)

        # ── Bottom Action Bar ─────────────────────────────────────────
        self.action_frame = ctk.CTkFrame(self, fg_color=BG_COLOR, corner_radius=0)
        self.action_frame.grid(row=2, column=0, sticky="ew", padx=30, pady=(0, 30))
        self.action_frame.grid_columnconfigure(0, weight=1)

        self.status_label = ctk.CTkLabel(
            self.action_frame,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=TEXT_DARK
        )
        self.status_label.grid(row=0, column=0, sticky="w", padx=10)

        # Load the data
        self.refresh()

    def update_theme(self, theme: dict):
        self.theme = theme
        self.configure(fg_color=theme["bg"])
        self.title_frame.configure(fg_color=theme["bg"])
        self.title_label.configure(text_color=theme["text"])
        self.btn_download.configure(
            fg_color=theme.get("button", theme["border"]),
            hover_color=theme.get("button_hover", theme["border"]),
            text_color=theme.get("button_text", theme["text"]),
        )
        self.btn_delete.configure(
            fg_color=theme.get("button", theme["border"]),
            hover_color=theme.get("button_hover", theme["border"]),
            text_color=theme.get("button_text", theme["text"]),
        )
        self.status_label.configure(text_color=theme.get("status_text", theme["text"]))
        self.table_wrapper.configure(fg_color=theme["bg"])
        self.scroll_frame.configure(fg_color=theme["bg"])
        self.action_frame.configure(fg_color=theme["bg"])
        if hasattr(self, "header_frame"):
            self.header_frame.configure(fg_color=theme.get("header", theme["card"]))
            for child in self.header_frame.winfo_children():
                if isinstance(child, ctk.CTkLabel):
                    child.configure(text_color=theme["text"])
        if hasattr(self, "row_frames"):
            for i, row in enumerate(self.row_frames):
                bg = theme["row_sel"] if i == self.selected_index else (theme["row_bg"] if i % 2 == 0 else theme["row_alt"])
                for cell in row:
                    cell.configure(fg_color=bg)
                    for child in cell.winfo_children():
                        if isinstance(child, ctk.CTkLabel):
                            child.configure(text_color=theme["text"])

    def _select_row(self, index: int):
        self.selected_index = index
        self.btn_download.configure(state="normal")
        self.btn_delete.configure(state="normal")
        self.status_label.configure(text="")

        if self.on_select:
            self.on_select(index)

        for i, row in enumerate(self.row_frames):
            if self.theme:
                bg = self.theme["row_sel"] if i == index else (self.theme["row_bg"] if i % 2 == 0 else self.theme["row_alt"])
                text_col = self.theme["text"] if i == index else self.theme["text"]
            else:
                bg = ROW_SEL_COLOR if i == index else (ROW_COLOR if i % 2 == 0 else ROW_ALT_COLOR)
                text_col = TEXT_LIGHT if i == index else TEXT_DARK
            for cell in row:
                cell.configure(fg_color=bg)
                for child in cell.winfo_children():
                    if isinstance(child, ctk.CTkLabel):
                        child.configure(text_color=text_col)

    def refresh(self) -> None:
        """Clears all rows and redraws from JSON."""
        self.selected_index = None
        self.row_frames.clear()
        self.btn_download.configure(state="disabled")
        self.btn_delete.configure(state="disabled")
        self.status_label.configure(text="")

        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        entries = load_library()
        if not entries:
            empty_text_color = self.theme.get("status_text", self.theme["text"]) if self.theme else TEXT_DARK
            ctk.CTkLabel(
                self.scroll_frame,
                text="Library is empty. Download a music to add it here.",
                font=ctk.CTkFont(family="Segoe UI", size=13),
                text_color=empty_text_color,
            ).grid(row=0, column=0, columnspan=3, pady=30)
            return

        for row_idx, entry in enumerate(entries):
            if self.theme:
                bg = self.theme["row_bg"] if row_idx % 2 == 0 else self.theme["row_alt"]
                text_col = self.theme["text"]
            else:
                bg = ROW_COLOR if row_idx % 2 == 0 else ROW_ALT_COLOR
                text_col = TEXT_DARK
            values = [entry.get("name", ""), entry.get("url", ""), entry.get("date_added", "")]
            
            row_cells = []
            for col, (val, width) in enumerate(zip(values, self.COL_WIDTHS)):
                cell = ctk.CTkFrame(
                    self.scroll_frame, fg_color=bg, corner_radius=0, height=38
                )
                cell.grid(row=row_idx, column=col, sticky="nsew", padx=(0, 2), pady=1)
                cell.grid_propagate(False)
                cell.grid_columnconfigure(0, weight=1)

                display = val if col != 1 else (val[:35] + "..." if len(val) > 35 else val)
                lbl = ctk.CTkLabel(
                    cell,
                    text=display,
                    font=ctk.CTkFont(family="Segoe UI", size=12),
                    text_color=text_col,
                    anchor="w",
                )
                lbl.grid(row=0, column=0, padx=(12, 6), sticky="w")
                
                # Click events
                # We consume the e (event) argument in lambda, storing the index value.
                cell.bind("<Button-1>", lambda e, idx=row_idx: self._select_row(idx))
                lbl.bind("<Button-1>", lambda e, idx=row_idx: self._select_row(idx))
                row_cells.append(cell)

            self.row_frames.append(row_cells)

    def _find_file_in_library(self, name: str):
        """Searches for a file with a similar name in the library folder."""
        if not os.path.exists(LIBRARY_DIR):
            return None
            
        # Search simply by removing special characters
        clean_name = re.sub(r'[^\w\s-]', '', name).strip().lower()
        
        for file in os.listdir(LIBRARY_DIR):
            if file == "library_data.json":
                continue
                
            clean_file = re.sub(r'[^\w\s-]', '', os.path.splitext(file)[0]).strip().lower()
            if clean_name in clean_file or clean_file in clean_name:
                return file
                
            if file.startswith(name[:10]): # if the first 10 characters match
                return file
                
        return None

    def _on_download_click(self):
        if self.selected_index is None:
            return
            
        entries = load_library()
        if self.selected_index >= len(entries):
            return
            
        entry = entries[self.selected_index]
        name = entry.get("name", "")
        
        file_match = self._find_file_in_library(name)
                
        if file_match:
            src = os.path.join(LIBRARY_DIR, file_match)
            dest = os.path.join(DOWNLOADS_DIR, file_match)
            try:
                shutil.copy2(src, dest)
                self.status_label.configure(text=f"Successfully downloaded: {file_match}")
            except Exception as e:
                self.status_label.configure(text=f"Copy error: {e}")
        else:
            self.status_label.configure(text=f"File not found: {name}")

    def _on_delete_click(self):
        if self.selected_index is None:
            return
            
        entries = load_library()
        if self.selected_index >= len(entries):
            return
            
        entry = entries.pop(self.selected_index)
        name = entry.get("name", "")
        
        save_library(entries)
        
        file_match = self._find_file_in_library(name)
        if file_match:
            try:
                os.remove(os.path.join(LIBRARY_DIR, file_match))
            except Exception as e:
                print(f"File deletion error: {e}")
        
        self.refresh()
        self.status_label.configure(text="Deletion successful.")
