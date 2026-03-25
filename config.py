from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv


def get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


BASE_DIR = get_base_dir()
BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))
ENV_PATH = BASE_DIR / ".env"
load_dotenv(ENV_PATH, override=True)

APP_TITLE = "YTHABERBOT v1"
WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 700
LEFT_PANEL_WIDTH = 300

VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
VIDEO_DURATION = 5
FPS = 24

REQUEST_TIMEOUT = 10
NEWS_LOOKBACK_HOURS = 48

OUTPUT_DIR = BASE_DIR / "output"
TEMP_DIR = BASE_DIR / "temp"
FONTS_DIR = BASE_DIR / "fonts"
SETTINGS_PATH = BASE_DIR / "settings.json"

BOLD_FONT_PATH = FONTS_DIR / "bold.ttf"
REGULAR_FONT_PATH = FONTS_DIR / "regular.ttf"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
TEMP_DIR.mkdir(parents=True, exist_ok=True)
FONTS_DIR.mkdir(parents=True, exist_ok=True)

DARK_THEME = {
    "window_bg": "#0f0f0f",
    "panel_bg": "#181818",
    "surface_bg": "#202020",
    "text": "#f1f1f1",
    "muted_text": "#aaaaaa",
    "soft_text": "#c7c7c7",
    "secondary_button": "#272727",
    "secondary_button_hover": "#323232",
    "primary_button": "#ff0033",
    "primary_button_hover": "#ff1f4d",
    "success_button": "#ff0033",
    "success_button_hover": "#ff1f4d",
    "border": "#2a2a2a",
    "input_bg": "#121212",
    "input_border": "#303030",
    "list_hover": "#222222",
    "list_selected": "#2a1620",
    "log_bg": "#111111",
    "log_text": "#e6e6e6",
    "accent": "#ff0033",
}
