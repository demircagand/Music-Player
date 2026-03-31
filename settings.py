import json
import os
import customtkinter as ctk

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "app_settings.json")

THEMES = {
    "dark": {
        "name": "Dark",
        "color": "#0d1b57",
        "bg": "#0d1b57",
        "text": "#ffffff",
        "card": "#19215c",
        "sidebar": "#121a4e",
        "playback_bg": "#121a4e",
        "border": "#5266d5",
        "button": "#3341a5",
        "button_hover": "#4a55c8",
        "input_bg": "#223675",
        "input_text": "#ffffff",
        "input_border": "#3b4f92",
        "progress_bg": "#1f2d5f",
        "progress_fg": "#5266d5",
        "row_bg": "#19215c",
        "row_alt": "#122041",
        "row_sel": "#3c5ace",
        "header": "#223675",
        "status_text": "#a0b3ff",
        "button_text": "#ffffff",
    },
    "pink": {
        "name": "Pink",
        "color": "#ffbcb8",
        "bg": "#ffbcb8",
        "text": "#5a1010",
        "card": "#ffe4e1",
        "sidebar": "#dd7a76",
        "playback_bg": "#ffbcb8",
        "border": "#f8908a",
        "button": "#f8908a",
        "button_hover": "#e07870",
        "input_bg": "#fff0ef",
        "input_text": "#5a1010",
        "input_border": "#f8908a",
        "progress_bg": "#ffe4e1",
        "progress_fg": "#f8908a",
        "row_bg": "#fff0ef",
        "row_alt": "#ffe4e1",
        "row_sel": "#e07870",
        "header": "#f8908a",
        "status_text": "#a03030",
        "button_text": "#ffffff",
    },
    "light": {
        "name": "Light",
        "color": "#ffffff",
        "bg": "#ffffff",
        "text": "#1f1f1f",
        "card": "#f2f2f2",
        "sidebar": "#dddddd",
        "playback_bg": "#f2f2f2",
        "border": "#c4c4c4",
        "button": "#6b6b6b",
        "button_hover": "#8c8c8c",
        "input_bg": "#ffffff",
        "input_text": "#1f1f1f",
        "input_border": "#c4c4c4",
        "progress_bg": "#e5e5e5",
        "progress_fg": "#6b6b6b",
        "row_bg": "#ffffff",
        "row_alt": "#f7f7f7",
        "row_sel": "#d0d0d0",
        "header": "#f0f0f0",
        "status_text": "#404040",
        "button_text": "#ffffff",
    },
}


def load_app_settings() -> dict:
    if not os.path.exists(CONFIG_FILE):
        return {}
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_app_settings(settings: dict) -> None:
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def get_saved_theme() -> str:
    return load_app_settings().get("theme", "pink")


def get_saved_volume() -> float:
    try:
        return float(load_app_settings().get("volume", 1.0))
    except Exception:
        return 1.0


def save_volume(volume: float):
    settings = load_app_settings()
    settings["volume"] = float(volume)
    save_app_settings(settings)


def apply_theme(app, theme_key: str):
    if theme_key not in THEMES:
        return

    app.current_theme = theme_key
    settings = load_app_settings()
    settings["theme"] = theme_key
    save_app_settings(settings)
    theme = THEMES[theme_key]

    app.configure(fg_color=theme["bg"])
    if hasattr(app, "content_area"):
        app.content_area.configure(fg_color=theme["bg"])
    if hasattr(app, "sidebar"):
        app.sidebar.configure(fg_color=theme.get("sidebar", theme["card"]))
    if hasattr(app, "playback_bar") and hasattr(app.playback_bar, "update_theme"):
        app.playback_bar.update_theme(theme)
    elif hasattr(app, "playback_bar"):
        app.playback_bar.configure(fg_color=theme.get("playback_bg", theme["card"]))
        app.playback_bar.track_label.configure(text_color=theme["text"])
        app.playback_bar.elapsed_label.configure(text_color=theme["text"])
        app.playback_bar.progress_canvas.configure(bg=theme.get("playback_bg", theme["card"]))
        button_color = theme.get("button", theme["border"])
        button_hover = theme.get("button_hover", theme["border"])
        app.playback_bar.btn_prev.configure(fg_color=button_color, hover_color=button_hover, text_color=theme.get("button_text", theme["text"]))
        app.playback_bar.btn_play.configure(fg_color=button_color, hover_color=button_hover, text_color=theme.get("button_text", theme["text"]))
        app.playback_bar.btn_next.configure(fg_color=button_color, hover_color=button_hover, text_color=theme.get("button_text", theme["text"]))

    if hasattr(app, "logo_label"):
        app.logo_label.configure(text_color=theme["text"])
    if hasattr(app, "separator"):
        app.separator.configure(fg_color=theme["border"])
    for button_attr in ("btn_download", "btn_library", "btn_settings", "btn_github"):
        if hasattr(app, button_attr):
            btn = getattr(app, button_attr)
            btn.configure(
                fg_color=theme.get("button", theme["border"]),
                hover_color=theme.get("button_hover", theme["border"]),
                text_color=theme.get("button_text", theme["text"]),
            )

    for label in getattr(app, "settings_text_labels", []):
        label.configure(text_color=theme["text"])

    for frame_key, frame in getattr(app, "theme_option_frames", {}).items():
        frame_theme = THEMES[frame_key]
        frame.configure(
            fg_color=frame_theme["card"],
            border_color=theme["border"] if frame_key == theme_key else frame_theme["border"],
        )

    if hasattr(app, "download_page") and hasattr(app.download_page, "update_theme"):
        app.download_page.update_theme(theme)
    if hasattr(app, "library_page") and hasattr(app.library_page, "update_theme"):
        app.library_page.update_theme(theme)

    if hasattr(app, "settings_page"):
        app.settings_page.configure(fg_color=theme.get("settings_bg", theme["bg"]))
    if hasattr(app, "settings_theme_container"):
        app.settings_theme_container.configure(fg_color=theme.get("settings_card", theme["card"]))
    if hasattr(app, "btn_clear_musics"):
        app.btn_clear_musics.configure(
            fg_color=theme.get("button", theme["border"]),
            hover_color=theme.get("button_hover", theme["border"]),
            text_color=theme.get("button_text", theme["text"])
        )


def build_settings_page(app, content_area):
    app.theme_option_frames = {}
    app.settings_text_labels = []

    settings_page = ctk.CTkFrame(content_area, fg_color=THEMES[app.current_theme]["bg"], corner_radius=0)
    settings_page.grid(row=0, column=0, sticky="nsew")
    settings_page.grid_rowconfigure(3, weight=1)
    settings_page.grid_columnconfigure(0, weight=1)
    settings_page.grid_remove()

    settings_title = ctk.CTkLabel(
        settings_page,
        text="Settings",
        font=ctk.CTkFont(family="Segoe UI", size=28, weight="bold"),
        text_color=THEMES[app.current_theme]["text"],
        anchor="w",
    )
    settings_title.grid(row=0, column=0, padx=24, pady=(24, 8), sticky="w")
    app.settings_text_labels.append(settings_title)

    theme_container = ctk.CTkFrame(
        settings_page,
        fg_color=THEMES[app.current_theme]["card"],
        corner_radius=20,
    )
    theme_container.grid(row=1, column=0, padx=24, pady=(0, 24), sticky="nsew")
    theme_container.grid_columnconfigure((0, 1, 2), weight=1)
    app.settings_theme_container = theme_container

    for index, theme_key in enumerate(["dark", "pink", "light"]):
        theme = THEMES[theme_key]
        option_frame = ctk.CTkFrame(
            theme_container,
            fg_color=theme["card"],
            corner_radius=20,
            border_width=2,
            border_color=theme["border"],
        )
        option_frame.grid(row=0, column=index, padx=12, pady=16, sticky="nsew")
        option_frame.grid_rowconfigure(0, weight=1)
        option_frame.grid_columnconfigure(0, weight=1)
        option_frame.bind("<Button-1>", lambda event, key=theme_key: apply_theme(app, key))

        color_block = ctk.CTkFrame(
            option_frame,
            fg_color=theme["color"],
            corner_radius=16,
            height=110,
        )
        color_block.grid(row=0, column=0, padx=16, pady=(16, 12), sticky="nsew")
        color_block.grid_propagate(False)
        color_block.bind("<Button-1>", lambda event, key=theme_key: apply_theme(app, key))

        label = ctk.CTkLabel(
            option_frame,
            text=theme["name"],
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            text_color=theme["text"],
        )
        label.grid(row=1, column=0, pady=(0, 20), sticky="s")
        label.bind("<Button-1>", lambda event, key=theme_key: apply_theme(app, key))
        app.settings_text_labels.append(label)
        app.theme_option_frames[theme_key] = option_frame

    from library import clear_all_musics

    def show_clear_confirmation():
        theme_key = app.current_theme
        theme = THEMES[theme_key]
        
        popup = ctk.CTkToplevel(app)
        popup.title("")
        popup.geometry("350x150")
        popup.resizable(False, False)
        popup.configure(fg_color=theme["bg"])
        popup.attributes("-topmost", True)
        popup.focus_force()
        popup.grab_set()
        
        popup.update_idletasks()
        x = app.winfo_x() + (app.winfo_width() - 350) // 2
        y = app.winfo_y() + (app.winfo_height() - 150) // 2
        popup.geometry(f"+{x}+{y}")
        
        msg_label = ctk.CTkLabel(
            popup,
            text="All songs will be deleted. Do you approve?",
            font=ctk.CTkFont(family="Segoe UI", size=14),
            text_color=theme["text"],
            wraplength=300
        )
        msg_label.pack(pady=(25, 20))
        
        btn_frame = ctk.CTkFrame(popup, fg_color="transparent")
        btn_frame.pack()
        
        def on_yes():
            clear_all_musics()
            if hasattr(app, "library_page"):
                app.library_page.refresh()
            if hasattr(app, "_ensure_track_loaded"):
                app._ensure_track_loaded()
            popup.destroy()
            
        def on_no():
            popup.destroy()
            
        btn_yes = ctk.CTkButton(
            btn_frame, text="yes", width=80, height=32, corner_radius=8,
            fg_color=theme.get("button", theme["border"]),
            hover_color=theme.get("button_hover", theme["border"]),
            text_color=theme.get("button_text", theme["text"]),
            command=on_yes
        )
        btn_yes.pack(side="left", padx=10)
        
        btn_no = ctk.CTkButton(
            btn_frame, text="no", width=80, height=32, corner_radius=8,
            fg_color=theme.get("button", theme["border"]),
            hover_color=theme.get("button_hover", theme["border"]),
            text_color=theme.get("button_text", theme["text"]),
            command=on_no
        )
        btn_no.pack(side="right", padx=10)

    btn_clear_musics = ctk.CTkButton(
        settings_page,
        text="Delete all songs",
        height=40,
        corner_radius=8,
        font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
        fg_color=THEMES[app.current_theme].get("button", THEMES[app.current_theme]["border"]),
        hover_color=THEMES[app.current_theme].get("button_hover", THEMES[app.current_theme]["border"]),
        text_color=THEMES[app.current_theme].get("button_text", THEMES[app.current_theme]["text"]),
        command=show_clear_confirmation
    )
    btn_clear_musics.grid(row=2, column=0, pady=(20, 20))
    app.btn_clear_musics = btn_clear_musics

    return settings_page
