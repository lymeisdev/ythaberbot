from __future__ import annotations

import math
import os
import platform
import re
import shutil
import urllib.request
import uuid
from io import BytesIO
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageColor, ImageDraw, ImageFont

from config import (
    FONTS_DIR,
    REQUEST_TIMEOUT,
    TEMP_DIR,
    VIDEO_HEIGHT,
    VIDEO_WIDTH,
)


BOLD_FONT_PATH = FONTS_DIR / "bold.ttf"
REGULAR_FONT_PATH = FONTS_DIR / "regular.ttf"
NOTO_REGULAR_FONT_PATH = FONTS_DIR / "noto_regular.ttf"
NOTO_BOLD_FONT_PATH = FONTS_DIR / "noto_bold.ttf"
NOTO_BLACK_FONT_PATH = FONTS_DIR / "noto_black.ttf"
DISPLAY_FONT_PATH = NOTO_BLACK_FONT_PATH
QUOTE_FONT_PATH = NOTO_REGULAR_FONT_PATH
HEADLINE_FONT_PATH = NOTO_BLACK_FONT_PATH
TITLE_FONT_PATH = NOTO_BLACK_FONT_PATH
BRAND_FONT_PATH = NOTO_BOLD_FONT_PATH

FONT_URLS = {
    BOLD_FONT_PATH: "https://github.com/dejavu-fonts/dejavu-fonts/raw/master/ttf/DejaVuSans-Bold.ttf",
    REGULAR_FONT_PATH: "https://github.com/dejavu-fonts/dejavu-fonts/raw/master/ttf/DejaVuSans.ttf",
    NOTO_REGULAR_FONT_PATH: "https://raw.githubusercontent.com/notofonts/noto-fonts/main/hinted/ttf/NotoSans/NotoSans-Regular.ttf",
    NOTO_BOLD_FONT_PATH: "https://raw.githubusercontent.com/notofonts/noto-fonts/main/hinted/ttf/NotoSans/NotoSans-Bold.ttf",
    NOTO_BLACK_FONT_PATH: "https://raw.githubusercontent.com/notofonts/noto-fonts/main/hinted/ttf/NotoSans/NotoSans-Black.ttf",
}

CARD_X = 98
CARD_Y = 132
CARD_W = 884
CARD_H = 1118
MAX_CARD_H = 1380
IMAGE_PADDING = 16
IMAGE_H = 548
MIN_IMAGE_H = 430
TEXT_AREA_H = CARD_H - (IMAGE_PADDING * 2) - IMAGE_H

VR_RED = "#D34A2C"
VR_ORANGE = "#F1B07D"
VR_GOLD = "#F8C443"
VR_NAVY = "#1B2142"
VR_BLUE = "#3147B9"
VR_BLACK = "#191919"


def _system_font_candidates(kind: str) -> list[str]:
    system = platform.system()

    if system == "Windows":
        mapping = {
            "bold": [
                "C:/Windows/Fonts/arialbd.ttf",
                "C:/Windows/Fonts/arial.ttf",
                "C:/Windows/Fonts/tahomabd.ttf",
            ],
            "regular": [
                "C:/Windows/Fonts/arial.ttf",
                "C:/Windows/Fonts/calibri.ttf",
                "C:/Windows/Fonts/tahoma.ttf",
            ],
            "display": [
                "C:/Windows/Fonts/bahnschrift.ttf",
                "C:/Windows/Fonts/arialbd.ttf",
            ],
            "quote": [
                "C:/Windows/Fonts/arial.ttf",
                "C:/Windows/Fonts/segoeui.ttf",
                "C:/Windows/Fonts/calibri.ttf",
            ],
            "headline": [
                "C:/Windows/Fonts/bahnschrift.ttf",
                "C:/Windows/Fonts/arialbd.ttf",
            ],
            "title": [
                "C:/Windows/Fonts/arialbd.ttf",
                "C:/Windows/Fonts/bahnschrift.ttf",
                "C:/Windows/Fonts/tahomabd.ttf",
                "C:/Windows/Fonts/calibrib.ttf",
            ],
            "brand": [
                "C:/Windows/Fonts/arialbd.ttf",
                "C:/Windows/Fonts/segoeuib.ttf",
                "C:/Windows/Fonts/tahomabd.ttf",
            ],
            "noto_regular": [
                "C:/Windows/Fonts/arial.ttf",
                "C:/Windows/Fonts/segoeui.ttf",
                "C:/Windows/Fonts/calibri.ttf",
            ],
            "noto_bold": [
                "C:/Windows/Fonts/arialbd.ttf",
                "C:/Windows/Fonts/segoeuib.ttf",
                "C:/Windows/Fonts/tahomabd.ttf",
            ],
            "noto_black": [
                "C:/Windows/Fonts/arialbd.ttf",
                "C:/Windows/Fonts/bahnschrift.ttf",
                "C:/Windows/Fonts/tahomabd.ttf",
            ],
        }
        return mapping[kind]

    if system == "Darwin":
        mapping = {
            "bold": [
                "/Library/Fonts/Arial Bold.ttf",
                "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            ],
            "regular": [
                "/Library/Fonts/Arial.ttf",
                "/System/Library/Fonts/Supplemental/Arial.ttf",
            ],
            "display": [
                "/System/Library/Fonts/Impact.ttf",
                "/Library/Fonts/Arial Bold.ttf",
            ],
            "quote": [
                "/Library/Fonts/Arial.ttf",
                "/System/Library/Fonts/Supplemental/Arial.ttf",
            ],
            "headline": [
                "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                "/System/Library/Fonts/Impact.ttf",
            ],
            "title": [
                "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                "/Library/Fonts/Arial Bold.ttf",
            ],
            "brand": [
                "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                "/Library/Fonts/Arial Bold.ttf",
            ],
            "noto_regular": [
                "/Library/Fonts/Arial.ttf",
                "/System/Library/Fonts/Supplemental/Arial.ttf",
            ],
            "noto_bold": [
                "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                "/Library/Fonts/Arial Bold.ttf",
            ],
            "noto_black": [
                "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                "/Library/Fonts/Arial Bold.ttf",
            ],
        }
        return mapping[kind]

    mapping = {
        "bold": [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        ],
        "regular": [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        ],
        "display": [
            "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        ],
        "quote": [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        ],
        "headline": [
            "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        ],
        "title": [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        ],
        "brand": [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        ],
        "noto_regular": [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        ],
        "noto_bold": [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        ],
        "noto_black": [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        ],
    }
    return mapping[kind]


def _copy_first_existing(candidates: list[str], target_path: Path) -> bool:
    for candidate in candidates:
        source = Path(candidate)
        if source.exists():
            target_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(source, target_path)
            return True
    return False


def ensure_fonts() -> bool:
    os.makedirs(FONTS_DIR, exist_ok=True)

    for path, url in FONT_URLS.items():
        if path.exists():
            continue
        try:
            with urllib.request.urlopen(url, timeout=10) as response:
                with open(path, "wb") as output_file:
                    output_file.write(response.read())
        except Exception:
            if path == BOLD_FONT_PATH:
                kind = "bold"
            elif path == REGULAR_FONT_PATH:
                kind = "regular"
            elif path == NOTO_REGULAR_FONT_PATH:
                kind = "noto_regular"
            elif path == NOTO_BOLD_FONT_PATH:
                kind = "noto_bold"
            elif path == NOTO_BLACK_FONT_PATH:
                kind = "noto_black"
            else:
                kind = "regular"
            if not _copy_first_existing(_system_font_candidates(kind), path):
                return False

    return all(
        path.exists()
        for path in (
            BOLD_FONT_PATH,
            REGULAR_FONT_PATH,
            NOTO_REGULAR_FONT_PATH,
            NOTO_BOLD_FONT_PATH,
            NOTO_BLACK_FONT_PATH,
        )
    )


def _load_font(path: Path, size: int, weight: int | None = None) -> ImageFont.ImageFont:
    try:
        font = ImageFont.truetype(str(path), size=size)
        if weight is not None and hasattr(font, "get_variation_axes") and hasattr(font, "set_variation_by_axes"):
            try:
                axes = font.get_variation_axes()
                if axes:
                    axis = axes[0]
                    min_weight = int(axis.get("minimum", 100))
                    max_weight = int(axis.get("maximum", 900))
                    font.set_variation_by_axes([max(min_weight, min(max_weight, int(weight)))])
            except Exception:
                pass
        return font
    except Exception:
        return ImageFont.load_default()


def _measure_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont) -> tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=font, stroke_width=0)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def _cover_resize(image: Image.Image, target_width: int, target_height: int) -> Image.Image:
    resampling_module = getattr(Image, "Resampling", Image)
    target_ratio = target_width / target_height
    image_ratio = image.width / image.height

    if image_ratio > target_ratio:
        resized_height = target_height
        resized_width = int(resized_height * image_ratio)
    else:
        resized_width = target_width
        resized_height = int(resized_width / image_ratio)

    resized = image.resize((resized_width, resized_height), resampling_module.LANCZOS)
    left = max((resized_width - target_width) // 2, 0)
    top = max((resized_height - target_height) // 2, 0)
    return resized.crop((left, top, left + target_width, top + target_height))


def _download_image(image_url: str) -> Image.Image:
    response = requests.get(image_url, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    return Image.open(BytesIO(response.content)).convert("RGB")


def _mix(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        int(c1[0] + ((c2[0] - c1[0]) * t)),
        int(c1[1] + ((c2[1] - c1[1]) * t)),
        int(c1[2] + ((c2[2] - c1[2]) * t)),
    )


def _parse_color(value: str | None, fallback: tuple[int, int, int]) -> tuple[int, int, int]:
    try:
        if value:
            return ImageColor.getrgb(value)
    except Exception:
        pass
    return fallback


def _darken(color: tuple[int, int, int], factor: float) -> tuple[int, int, int]:
    return tuple(max(0, min(255, int(channel * factor))) for channel in color)


def _lighten(color: tuple[int, int, int], amount: float) -> tuple[int, int, int]:
    return tuple(max(0, min(255, int(channel + ((255 - channel) * amount)))) for channel in color)


def _gradient_color(stops: list[tuple[float, tuple[int, int, int]]], value: float) -> tuple[int, int, int]:
    if value <= stops[0][0]:
        return stops[0][1]
    if value >= stops[-1][0]:
        return stops[-1][1]

    for index in range(1, len(stops)):
        left_t, left_color = stops[index - 1]
        right_t, right_color = stops[index]
        if value <= right_t:
            local_t = (value - left_t) / (right_t - left_t)
            return _mix(left_color, right_color, local_t)
    return stops[-1][1]


def _paint_gradient(canvas: Image.Image, stops: list[tuple[float, tuple[int, int, int]]]) -> None:
    width, height = canvas.size
    draw = ImageDraw.Draw(canvas)
    for y in range(height):
        color = _gradient_color(stops, y / max(height - 1, 1))
        draw.line((0, y, width, y), fill=color)


def _draw_common_vignette(canvas: Image.Image) -> None:
    width, height = canvas.size
    vignette = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    vignette_draw = ImageDraw.Draw(vignette)
    for i in range(0, 130, 10):
        alpha = int(7 + (i * 0.7))
        vignette_draw.rounded_rectangle((i, i, width - i, height - i), radius=120, outline=(0, 0, 0, alpha), width=18)
    canvas.alpha_composite(vignette)


def _draw_sports_background(
    canvas: Image.Image,
    header_rgb: tuple[int, int, int],
    footer_rgb: tuple[int, int, int],
    accent_rgb: tuple[int, int, int],
    accent_secondary: tuple[int, int, int],
) -> None:
    width, height = canvas.size
    stops = [
        (0.0, _darken(header_rgb, 0.48)),
        (0.38, _mix(header_rgb, accent_secondary, 0.35)),
        (0.68, _lighten(accent_secondary, 0.1)),
        (1.0, _darken(footer_rgb, 0.42)),
    ]
    _paint_gradient(canvas, stops)

    field = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(field)

    for stripe in range(0, width, 120):
        tone = _lighten(accent_secondary, 0.06 if (stripe // 120) % 2 == 0 else 0.0)
        draw.rectangle((stripe, 0, stripe + 120, height), fill=(tone[0], tone[1], tone[2], 26))

    line_color = (*_lighten(accent_rgb, 0.58), 120)
    draw.rounded_rectangle((70, 92, width - 70, height - 100), radius=54, outline=line_color, width=10)
    draw.line((width // 2, 92, width // 2, height - 100), fill=line_color, width=8)
    draw.ellipse((width // 2 - 120, 860, width // 2 + 120, 1100), outline=line_color, width=8)
    draw.rectangle((120, 220, 310, 520), outline=line_color, width=8)
    draw.rectangle((width - 310, 220, width - 120, 520), outline=line_color, width=8)
    draw.rectangle((120, height - 520, 310, height - 220), outline=line_color, width=8)
    draw.rectangle((width - 310, height - 520, width - 120, height - 220), outline=line_color, width=8)

    glow = _lighten(accent_rgb, 0.28)
    draw.ellipse((width - 390, 70, width - 80, 380), fill=(glow[0], glow[1], glow[2], 56))
    draw.ellipse((40, height - 540, 360, height - 220), fill=(glow[0], glow[1], glow[2], 28))
    canvas.alpha_composite(field)

    ball = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    ball_draw = ImageDraw.Draw(ball)
    ball_box = (width - 390, 94, width - 120, 364)
    ball_draw.ellipse(ball_box, fill=(255, 255, 255, 58), outline=(255, 255, 255, 94), width=5)
    cx = (ball_box[0] + ball_box[2]) // 2
    cy = (ball_box[1] + ball_box[3]) // 2
    pentagon = [
        (cx, cy - 48),
        (cx + 45, cy - 15),
        (cx + 28, cy + 36),
        (cx - 28, cy + 36),
        (cx - 45, cy - 15),
    ]
    ball_draw.polygon(pentagon, fill=(25, 25, 25, 70))
    for px, py in pentagon:
        ball_draw.line((cx, cy - 6, px, py), fill=(35, 35, 35, 60), width=4)
    canvas.alpha_composite(ball)

    crowd = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    crowd_draw = ImageDraw.Draw(crowd)
    crowd_fill = (*_darken(footer_rgb, 0.32), 255)
    crowd_draw.rectangle((0, 1755, width, height), fill=crowd_fill)
    for x in range(-80, width + 120, 110):
        crowd_draw.ellipse((x, 1700, x + 180, 1835), fill=crowd_fill)
    canvas.alpha_composite(crowd)
    _draw_common_vignette(canvas)


def _draw_finance_background(
    canvas: Image.Image,
    header_rgb: tuple[int, int, int],
    footer_rgb: tuple[int, int, int],
    accent_rgb: tuple[int, int, int],
    accent_secondary: tuple[int, int, int],
) -> None:
    width, height = canvas.size
    stops = [
        (0.0, _darken(header_rgb, 0.42)),
        (0.42, _mix(header_rgb, accent_secondary, 0.22)),
        (0.78, _darken(footer_rgb, 0.74)),
        (1.0, _darken(footer_rgb, 0.36)),
    ]
    _paint_gradient(canvas, stops)

    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    grid = (*_lighten(accent_secondary, 0.22), 30)
    for x in range(0, width, 90):
        draw.line((x, 0, x, height), fill=grid, width=1)
    for y in range(0, height, 120):
        draw.line((0, y, width, y), fill=grid, width=1)

    chart_points = [(90, 1500), (220, 1420), (330, 1470), (450, 1310), (590, 1370), (720, 1180), (860, 1060), (1000, 920)]
    draw.line(chart_points, fill=(*_lighten(accent_rgb, 0.18), 200), width=12, joint="curve")
    for x, y in chart_points[1:-1]:
        draw.ellipse((x - 12, y - 12, x + 12, y + 12), fill=(*_lighten(accent_rgb, 0.38), 220))

    bars = [(130, 1560, 200, 1320), (250, 1560, 320, 1240), (370, 1560, 440, 1290), (490, 1560, 560, 1120), (610, 1560, 680, 1190)]
    for x1, y1, x2, y2 in bars:
        draw.rounded_rectangle((x1, y2, x2, y1), radius=10, fill=(*_lighten(accent_secondary, 0.1), 120))

    for label, x, y in (("$", 110, 170), ("€", 900, 220), ("₿", 820, 460), ("%", 160, 540)):
        font = _load_font(BRAND_FONT_PATH, 96, weight=820)
        draw.text((x, y), label, font=font, fill=(*_lighten(accent_rgb, 0.44), 55))

    city_fill = (*_darken(footer_rgb, 0.24), 255)
    draw.rectangle((0, 1760, width, height), fill=city_fill)
    for start_x, top_y, w in ((70, 1600, 90), (190, 1520, 120), (350, 1475, 110), (500, 1555, 95), (650, 1505, 125), (840, 1450, 110)):
        draw.rectangle((start_x, top_y, start_x + w, 1760), fill=city_fill)

    canvas.alpha_composite(layer)
    _draw_common_vignette(canvas)


def _draw_tech_background(
    canvas: Image.Image,
    header_rgb: tuple[int, int, int],
    footer_rgb: tuple[int, int, int],
    accent_rgb: tuple[int, int, int],
    accent_secondary: tuple[int, int, int],
) -> None:
    width, height = canvas.size
    stops = [
        (0.0, _darken(header_rgb, 0.34)),
        (0.38, _mix(header_rgb, accent_secondary, 0.18)),
        (0.76, _darken(footer_rgb, 0.7)),
        (1.0, _darken(footer_rgb, 0.3)),
    ]
    _paint_gradient(canvas, stops)

    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    line_color = (*_lighten(accent_secondary, 0.22), 62)
    node_color = (*_lighten(accent_rgb, 0.34), 150)

    for x in range(80, width, 140):
        draw.line((x, 100, x, height - 140), fill=line_color, width=2)
    for y in range(140, height, 150):
        draw.line((70, y, width - 70, y), fill=line_color, width=2)

    circuits = [
        [(120, 260), (280, 260), (280, 410), (470, 410)],
        [(720, 220), (860, 220), (860, 380), (980, 380)],
        [(190, 1200), (340, 1200), (340, 1020), (540, 1020), (540, 900)],
        [(680, 1250), (830, 1250), (830, 1090), (1010, 1090)],
    ]
    for path in circuits:
        draw.line(path, fill=(*_lighten(accent_rgb, 0.12), 170), width=8)
        for x, y in path:
            draw.ellipse((x - 11, y - 11, x + 11, y + 11), fill=node_color)

    for x, y, r in ((210, 720, 80), (840, 620, 110), (900, 1310, 70)):
        glow = _lighten(accent_secondary, 0.2)
        draw.ellipse((x - r, y - r, x + r, y + r), outline=(glow[0], glow[1], glow[2], 86), width=4)
        draw.ellipse((x - r // 2, y - r // 2, x + r // 2, y + r // 2), fill=(glow[0], glow[1], glow[2], 26))

    canvas.alpha_composite(layer)
    _draw_common_vignette(canvas)


def _draw_magazine_background(
    canvas: Image.Image,
    header_rgb: tuple[int, int, int],
    footer_rgb: tuple[int, int, int],
    accent_rgb: tuple[int, int, int],
    accent_secondary: tuple[int, int, int],
) -> None:
    width, height = canvas.size
    stops = [
        (0.0, _darken(header_rgb, 0.42)),
        (0.34, _mix(header_rgb, accent_rgb, 0.18)),
        (0.7, _mix(footer_rgb, accent_secondary, 0.15)),
        (1.0, _darken(footer_rgb, 0.28)),
    ]
    _paint_gradient(canvas, stops)

    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    spotlight_a = [(-120, -40), (280, -40), (480, 1480), (120, 1480)]
    spotlight_b = [(800, -40), (1180, -40), (940, 1480), (620, 1480)]
    gold = _lighten(accent_secondary, 0.18)
    pink = _lighten(accent_rgb, 0.16)
    draw.polygon(spotlight_a, fill=(gold[0], gold[1], gold[2], 42))
    draw.polygon(spotlight_b, fill=(pink[0], pink[1], pink[2], 36))

    for x, y, r, alpha in (
        (120, 210, 110, 44),
        (900, 180, 85, 38),
        (240, 640, 65, 30),
        (900, 760, 90, 28),
        (170, 1460, 120, 22),
    ):
        color = _lighten(accent_rgb, 0.24)
        draw.ellipse((x - r, y - r, x + r, y + r), fill=(color[0], color[1], color[2], alpha))

    stage_fill = (*_darken(footer_rgb, 0.22), 255)
    draw.rectangle((0, 1780, width, height), fill=stage_fill)
    for x in (140, 330, 540, 740, 940):
        draw.rectangle((x, 1500, x + 26, height), fill=(*_darken(footer_rgb, 0.15), 255))

    canvas.alpha_composite(layer)
    _draw_common_vignette(canvas)


def _draw_background(canvas: Image.Image, theme: dict[str, str]) -> None:
    header_rgb = _parse_color(theme.get("header_bg_color"), (75, 16, 18))
    footer_rgb = _parse_color(theme.get("footer_bg_color"), (36, 8, 10))
    accent_rgb = _parse_color(theme.get("accent_color_1"), (211, 74, 44))
    accent_secondary = _parse_color(theme.get("accent_color_2"), (49, 71, 185))
    background_style = str(theme.get("background_style", "vatan_ruhu"))

    if background_style == "sports_field":
        _draw_sports_background(canvas, header_rgb, footer_rgb, accent_rgb, accent_secondary)
        return
    if background_style == "finance_board":
        _draw_finance_background(canvas, header_rgb, footer_rgb, accent_rgb, accent_secondary)
        return
    if background_style == "tech_grid":
        _draw_tech_background(canvas, header_rgb, footer_rgb, accent_rgb, accent_secondary)
        return
    if background_style == "spotlight_stage":
        _draw_magazine_background(canvas, header_rgb, footer_rgb, accent_rgb, accent_secondary)
        return

    width, height = canvas.size
    stops = [
        (0.0, _darken(header_rgb, 0.52)),
        (0.24, _mix(_darken(header_rgb, 0.82), _darken(accent_secondary, 0.55), 0.32)),
        (0.55, _mix(accent_rgb, _lighten(footer_rgb, 0.12), 0.35)),
        (0.82, _mix(_darken(footer_rgb, 0.9), _darken(accent_rgb, 0.72), 0.25)),
        (1.0, _darken(footer_rgb, 0.36)),
    ]
    _paint_gradient(canvas, stops)

    glow_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_layer)
    warm_glow = _lighten(accent_rgb, 0.18)
    cool_glow = _lighten(accent_secondary, 0.12)
    glow_draw.ellipse((-120, -100, width + 120, 920), fill=(warm_glow[0], warm_glow[1], warm_glow[2], 56))
    glow_draw.ellipse((80, 920, width - 80, height + 240), fill=(cool_glow[0], cool_glow[1], cool_glow[2], 32))
    canvas.alpha_composite(glow_layer)

    _draw_river(canvas, accent_rgb)
    _draw_skyline(canvas, footer_rgb)
    _draw_common_vignette(canvas)


def _draw_river(canvas: Image.Image, accent_rgb: tuple[int, int, int]) -> None:
    width, height = canvas.size
    river = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(river)
    path = [
        (540, height + 10),
        (430, 1770),
        (565, 1610),
        (500, 1470),
        (600, 1330),
        (548, 1180),
    ]

    for band_width, color in (
        (220, (*_darken(accent_rgb, 0.52), 255)),
        (170, (*_darken(accent_rgb, 0.72), 255)),
        (112, (*_lighten(accent_rgb, 0.18), 255)),
        (66, (*_lighten(accent_rgb, 0.42), 240)),
    ):
        draw.line(path, fill=color, width=band_width, joint="curve")

    canvas.alpha_composite(river)


def _draw_dome(draw: ImageDraw.ImageDraw, x: int, base_y: int, width: int, height: int, fill: tuple[int, int, int, int]) -> None:
    draw.pieslice((x, base_y - height, x + width, base_y), start=180, end=360, fill=fill)
    draw.rectangle((x + int(width * 0.15), base_y - height // 2, x + int(width * 0.85), base_y + 6), fill=fill)


def _draw_minaret(draw: ImageDraw.ImageDraw, x: int, ground_y: int, height: int, fill: tuple[int, int, int, int]) -> None:
    shaft_w = max(6, height // 16)
    draw.rectangle((x, ground_y - height, x + shaft_w, ground_y), fill=fill)
    draw.polygon(
        [
            (x - shaft_w // 2, ground_y - height),
            (x + shaft_w // 2, ground_y - height - shaft_w * 3),
            (x + shaft_w + shaft_w // 2, ground_y - height),
        ],
        fill=fill,
    )
    balcony_y = ground_y - int(height * 0.55)
    draw.rectangle((x - shaft_w, balcony_y, x + shaft_w * 2, balcony_y + 8), fill=fill)


def _draw_skyline(canvas: Image.Image, footer_rgb: tuple[int, int, int]) -> None:
    width, height = canvas.size
    skyline = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(skyline)
    fill = (*_darken(footer_rgb, 0.28), 255)
    ground_y = 1770

    draw.rectangle((0, ground_y, width, height), fill=fill)

    _draw_dome(draw, 20, 1765, 180, 95, fill)
    _draw_minaret(draw, 168, 1765, 255, fill)
    _draw_dome(draw, 182, 1765, 245, 130, fill)
    _draw_minaret(draw, 410, 1765, 310, fill)
    _draw_dome(draw, 435, 1765, 160, 82, fill)
    _draw_minaret(draw, 565, 1765, 240, fill)
    _draw_dome(draw, 600, 1765, 280, 145, fill)
    _draw_minaret(draw, 850, 1765, 330, fill)
    _draw_dome(draw, 850, 1765, 190, 102, fill)
    _draw_minaret(draw, 1004, 1765, 245, fill)

    pole_fill = (*_darken(footer_rgb, 0.18), 255)
    for x in (138, 780):
        draw.rectangle((x, 1180, x + 22, height), fill=pole_fill)
        draw.rectangle((x - 42, 1180, x + 64, 1216), fill=pole_fill)

    canvas.alpha_composite(skyline)


def _normalize_highlight(word: str) -> str:
    return re.sub(r"^\W+|\W+$", "", word, flags=re.UNICODE).casefold()


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    words = text.split()
    if not words:
        return []

    lines: list[str] = []
    current = words[0]

    for word in words[1:]:
        candidate = f"{current} {word}"
        if _measure_text(draw, candidate, font)[0] <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _fit_font_size(
    text: str,
    path: Path,
    start_size: int,
    min_size: int,
    max_width: int,
    max_lines: int,
    max_height: int | None = None,
    line_spacing: float = 1.0,
    weight: int | None = None,
) -> tuple[ImageFont.ImageFont, list[str]]:
    probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    draw = ImageDraw.Draw(probe)

    for size in range(start_size, min_size - 1, -2):
        font = _load_font(path, size, weight=weight)
        lines = _wrap_text(draw, text, font, max_width)
        line_height = int(_measure_text(draw, "AG", font)[1] * line_spacing)
        total_height = len(lines) * line_height
        if len(lines) <= max_lines and (max_height is None or total_height <= max_height):
            return font, lines

    font = _load_font(path, min_size, weight=weight)
    lines = _wrap_text(draw, text, font, max_width)[:max_lines]
    return font, lines


def _draw_text_with_stroke(
    draw: ImageDraw.ImageDraw,
    position: tuple[int, int],
    text: str,
    font: ImageFont.ImageFont,
    fill: str,
    stroke_fill: str,
    stroke_width: int,
) -> None:
    draw.text(
        position,
        text,
        font=font,
        fill=fill,
        stroke_width=stroke_width,
        stroke_fill=stroke_fill,
    )


def _star_points(center_x: int, center_y: int, outer_radius: int, inner_radius: int) -> list[tuple[float, float]]:
    points: list[tuple[float, float]] = []
    for point_index in range(10):
        angle = (point_index * 36) - 90
        angle_radians = math.radians(angle)
        radius = outer_radius if point_index % 2 == 0 else inner_radius
        points.append(
            (
                center_x + (radius * math.cos(angle_radians)),
                center_y + (radius * math.sin(angle_radians)),
            )
        )
    return points


def _build_logo_stamp(scale: float, text: str, opacity: int) -> Image.Image:
    title_lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not title_lines:
        title_lines = ["Vatan", "Ruhu"]
    if len(title_lines) == 1:
        title_lines = [title_lines[0], ""]

    symbol_size = max(32, int(56 * scale))
    title_font = _load_font(BRAND_FONT_PATH, max(16, int(23 * scale)), weight=760)
    subtitle_font = _load_font(BRAND_FONT_PATH, max(16, int(23 * scale)), weight=760)

    probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    probe_draw = ImageDraw.Draw(probe)
    title_w, title_h = _measure_text(probe_draw, title_lines[0], title_font)
    subtitle_w, subtitle_h = _measure_text(probe_draw, title_lines[1], subtitle_font)

    text_width = max(title_w, subtitle_w)
    stamp_w = symbol_size + int(14 * scale) + text_width + 8
    stamp_h = max(symbol_size, title_h + subtitle_h + int(6 * scale))

    stamp = Image.new("RGBA", (stamp_w, stamp_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(stamp)

    white = (255, 255, 255, opacity)
    alpha_mask = Image.new("L", (symbol_size, symbol_size), 0)
    alpha_draw = ImageDraw.Draw(alpha_mask)
    alpha_draw.ellipse((0, 0, symbol_size - 1, symbol_size - 1), fill=opacity)

    inner_left = int(symbol_size * 0.42)
    inner_top = int(symbol_size * 0.12)
    inner_size = int(symbol_size * 0.74)
    alpha_draw.ellipse((inner_left, inner_top, inner_left + inner_size, inner_top + inner_size), fill=0)

    crescent = Image.new("RGBA", (symbol_size, symbol_size), (255, 255, 255, 0))
    crescent.putalpha(alpha_mask)
    stamp.alpha_composite(crescent, (0, (stamp_h - symbol_size) // 2))

    star_cx = int(symbol_size * 0.79)
    star_cy = int(symbol_size * 0.50)
    star_outer = max(4, int(symbol_size * 0.14))
    star_inner = max(2, int(star_outer * 0.45))
    star_layer = Image.new("RGBA", (symbol_size, symbol_size), (0, 0, 0, 0))
    star_draw = ImageDraw.Draw(star_layer)
    star_draw.polygon(_star_points(star_cx, star_cy, star_outer, star_inner), fill=white)
    stamp.alpha_composite(star_layer, (0, (stamp_h - symbol_size) // 2))

    text_x = symbol_size + int(12 * scale)
    text_y = max(0, (stamp_h - (title_h + subtitle_h)) // 2 - int(2 * scale))
    draw.text((text_x, text_y), title_lines[0], font=title_font, fill=white)
    if title_lines[1]:
        draw.text((text_x, text_y + title_h - int(1 * scale)), title_lines[1], font=subtitle_font, fill=white)

    return stamp


def _draw_logo(canvas: Image.Image, position: tuple[int, int], scale: float, text: str, opacity: int = 255) -> None:
    stamp = _build_logo_stamp(scale, text, opacity)
    canvas.alpha_composite(stamp, position)


def _draw_overlay_text(
    draw: ImageDraw.ImageDraw,
    overlay_text: str,
    area: tuple[int, int, int, int],
    theme: dict[str, str],
) -> None:
    left, top, right, bottom = area
    max_width = right - left
    clean = overlay_text.replace('"', "").strip()

    font, lines = _fit_font_size(clean, HEADLINE_FONT_PATH, 88, 44, max_width, 2, weight=860)
    lines = lines[:2]
    if len(lines) == 1 and len(clean.split()) > 3:
        words = clean.split()
        split_index = max(1, len(words) // 2)
        lines = [" ".join(words[:split_index]), " ".join(words[split_index:])]

    line_height = int(_measure_text(draw, "AG", font)[1] * 0.92)
    total_height = len(lines) * line_height
    current_y = bottom - total_height - 26
    headline_base = theme.get("headline_accent_color", theme.get("accent_color_1", VR_GOLD))
    headline_color = _lighten(_parse_color(headline_base, ImageColor.getrgb(VR_GOLD)), 0.2)

    for index, line in enumerate(lines):
        fill = "#{:02X}{:02X}{:02X}".format(*headline_color) if index == 0 else "#FFFFFF"
        text_width, _ = _measure_text(draw, line, font)
        x = left + ((max_width - text_width) // 2)
        _draw_text_with_stroke(draw, (x, current_y), line, font, fill, "#1A120F", 6)
        current_y += line_height


def _draw_centered_lines(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    font: ImageFont.ImageFont,
    area: tuple[int, int, int, int],
    fill: str,
    stroke_fill: str | None = None,
    stroke_width: int = 0,
    line_spacing: float = 1.0,
) -> int:
    left, top, right, bottom = area
    line_height = int(_measure_text(draw, "Ag", font)[1] * line_spacing)
    total_height = len(lines) * line_height
    current_y = top + max(0, ((bottom - top) - total_height) // 2)

    for line in lines:
        width, _ = _measure_text(draw, line, font)
        x = left + ((right - left - width) // 2)
        draw.text(
            (x, current_y),
            line,
            font=font,
            fill=fill,
            stroke_fill=stroke_fill,
            stroke_width=stroke_width,
        )
        current_y += line_height
    return current_y


def _draw_source_title(draw: ImageDraw.ImageDraw, source_text: str, area: tuple[int, int, int, int], theme: dict[str, str]) -> int:
    clean_source = source_text.rstrip(":").strip()
    max_width = area[2] - area[0] - 30
    font, lines = _fit_font_size(
        clean_source + ":",
        TITLE_FONT_PATH,
        72,
        36,
        max_width,
        2,
        max_height=area[3] - area[1],
        line_spacing=0.94,
        weight=820,
    )

    generic = any(keyword in clean_source.casefold() for keyword in ("sosyal", "kullanici", "haber", "kaynak", "vatandas"))
    primary_text = theme.get("text_accent_primary", theme.get("accent_color_1", VR_RED))
    fill = primary_text if generic else VR_BLACK
    return _draw_centered_lines(draw, lines, font, area, fill=fill, line_spacing=1.0)


def _measure_source_block_height(source_text: str, text_width: int) -> int:
    probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    draw = ImageDraw.Draw(probe)
    clean_source = source_text.rstrip(":").strip()
    max_width = text_width - 40 - 30
    font, lines = _fit_font_size(
        clean_source + ":",
        TITLE_FONT_PATH,
        72,
        36,
        max_width,
        2,
        line_spacing=0.94,
        weight=820,
    )
    line_height = int(_measure_text(draw, "Ag", font)[1] * 1.0)
    return max(176, len(lines) * line_height + 56)


def _measure_body_block_height(body_text: str, text_width: int) -> int:
    probe = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    draw = ImageDraw.Draw(probe)
    quote_text = f'"{body_text.strip().strip(chr(34))}"'
    max_width = text_width - 48
    font, lines = _fit_font_size(
        quote_text,
        QUOTE_FONT_PATH,
        48,
        24,
        max_width,
        13,
        line_spacing=1.0,
        weight=640,
    )
    line_height = int(_measure_text(draw, "Ag", font)[1] * 1.08)
    return max(320, len(lines) * line_height + 56)


def _draw_quote_body(
    draw: ImageDraw.ImageDraw,
    body_text: str,
    highlight_words: list[str],
    area: tuple[int, int, int, int],
    theme: dict[str, str],
) -> None:
    max_width = area[2] - area[0] - 24
    quote_text = f'"{body_text.strip().strip(chr(34))}"'
    font, lines = _fit_font_size(
        quote_text,
        QUOTE_FONT_PATH,
        48,
        24,
        max_width,
        13,
        max_height=area[3] - area[1],
        line_spacing=1.0,
        weight=640,
    )
    lines = lines[:13]
    if not lines:
        return

    line_height = int(_measure_text(draw, "Ag", font)[1] * 1.08)
    total_height = len(lines) * line_height
    current_y = area[1] + max(0, ((area[3] - area[1]) - total_height) // 2)
    highlights = {_normalize_highlight(word) for word in highlight_words}
    text_primary = theme.get("text_accent_primary", theme.get("accent_color_1", VR_RED))
    text_secondary = theme.get("text_accent_secondary", theme.get("accent_color_2", VR_BLUE))
    base_colors = [
        text_secondary,
        VR_BLACK,
        text_primary,
        VR_BLACK,
        text_secondary,
        VR_BLACK,
    ]

    for index, line in enumerate(lines):
        words = line.split()
        if not words:
            current_y += line_height
            continue

        default_color = base_colors[index % len(base_colors)]
        word_sizes: list[int] = []
        total_width = 0
        for word in words:
            width, _ = _measure_text(draw, word, font)
            word_sizes.append(width)
            total_width += width
        space_width = _measure_text(draw, " ", font)[0]
        total_width += space_width * (len(words) - 1)
        current_x = area[0] + ((area[2] - area[0] - total_width) // 2)

        for word, word_width in zip(words, word_sizes):
            normalized = _normalize_highlight(word)
            color = default_color
            if normalized in highlights or any(char.isdigit() for char in word):
                color = text_primary
            draw.text((current_x, current_y), word, font=font, fill=color)
            current_x += word_width + space_width

        current_y += line_height


def _draw_handle(draw: ImageDraw.ImageDraw, handle: str) -> None:
    font = _load_font(BRAND_FONT_PATH, 62, weight=780)
    text = handle if handle.startswith("@") else f"@{handle.lstrip('@')}"
    width, height = _measure_text(draw, text, font)
    x = (VIDEO_WIDTH - width) // 2
    y = 1645
    _draw_text_with_stroke(draw, (x, y), text, font, "#FFFFFF", "#15070A", 5)


def create_frame(
    news_data: dict[str, Any],
    ai_data: dict[str, Any],
    theme: dict[str, str],
    channel_name: str,
    handle: str,
) -> str:
    if not ensure_fonts():
        raise FileNotFoundError("fonts/bold.ttf bulunamadi. Lutfen fonts klasorune font ekleyin.")

    image_url = str(news_data.get("image_url") or "").strip()
    if not image_url:
        raise ValueError("Gorsel bulunamadi, haber atlaniyor.")

    overlay_text = str(ai_data.get("overlay_text", "") or "").strip()
    body_text = str(ai_data.get("body_text", "") or "").strip()
    highlight_words = list(ai_data.get("highlight_words", []))

    if not body_text:
        raise ValueError("Body text bos geldi.")

    canvas = Image.new("RGBA", (VIDEO_WIDTH, VIDEO_HEIGHT), (0, 0, 0, 255))
    _draw_background(canvas, theme)

    border_color = theme.get("border_color", VR_NAVY)
    accent_color = theme.get("accent_color_1", VR_ORANGE)
    accent_rgb = _parse_color(accent_color, ImageColor.getrgb(VR_ORANGE))
    frame_fill = "#{:02X}{:02X}{:02X}".format(*_lighten(accent_rgb, 0.18))
    image_outline = "#{:02X}{:02X}{:02X}".format(*_lighten(accent_rgb, 0.48))
    card_fill = "#{:02X}{:02X}{:02X}".format(*_darken(_parse_color(border_color, ImageColor.getrgb(VR_NAVY)), 0.92))

    draw = ImageDraw.Draw(canvas)
    header_brand = channel_name.strip() or "Vatan\nRuhu"
    if "\n" not in header_brand:
        parts = header_brand.split()
        if len(parts) >= 2:
            header_brand = f"{parts[0]}\n{' '.join(parts[1:3])}"
    _draw_logo(canvas, (442, 30), 1.0, header_brand, opacity=240)

    text_panel_width = CARD_W - (IMAGE_PADDING * 2)
    body_height = _measure_body_block_height(body_text, text_panel_width)
    required_text_height = body_height + 56

    card_height = CARD_H
    image_height = IMAGE_H
    base_text_height = card_height - (IMAGE_PADDING * 2) - image_height
    extra_needed = max(0, required_text_height - base_text_height)

    if extra_needed:
        card_growth = min(extra_needed, MAX_CARD_H - CARD_H)
        card_height += card_growth
        extra_needed -= card_growth
        if extra_needed:
            image_height = max(MIN_IMAGE_H, IMAGE_H - extra_needed)

    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)
    shadow_draw.rounded_rectangle((CARD_X + 10, CARD_Y + 16, CARD_X + CARD_W + 10, CARD_Y + card_height + 16), radius=34, fill=(0, 0, 0, 90))
    canvas.alpha_composite(shadow)

    card_outer = (CARD_X, CARD_Y, CARD_X + CARD_W, CARD_Y + card_height)
    draw.rounded_rectangle(card_outer, radius=32, fill=card_fill, outline="#090B19", width=4)

    image_outer = (
        CARD_X + IMAGE_PADDING,
        CARD_Y + IMAGE_PADDING,
        CARD_X + CARD_W - IMAGE_PADDING,
        CARD_Y + IMAGE_PADDING + image_height,
    )
    draw.rounded_rectangle(image_outer, radius=18, fill=frame_fill, outline=image_outline, width=2)

    image_inner = (
        image_outer[0] + 8,
        image_outer[1] + 8,
        image_outer[2] - 8,
        image_outer[3] - 8,
    )
    downloaded = _download_image(image_url)
    covered = _cover_resize(downloaded, image_inner[2] - image_inner[0], image_inner[3] - image_inner[1])
    canvas.paste(covered.convert("RGBA"), (image_inner[0], image_inner[1]))

    fade = Image.new("L", (image_inner[2] - image_inner[0], image_inner[3] - image_inner[1]), 0)
    fade_draw = ImageDraw.Draw(fade)
    for y in range(fade.size[1]):
        alpha = 0
        if y > fade.size[1] * 0.55:
            alpha = min(170, int(((y - fade.size[1] * 0.55) / (fade.size[1] * 0.45)) * 170))
        fade_draw.line((0, y, fade.size[0], y), fill=alpha)
    overlay = Image.new("RGBA", fade.size, (0, 0, 0, 0))
    overlay.putalpha(fade)
    canvas.alpha_composite(overlay, (image_inner[0], image_inner[1]))

    _draw_logo(canvas, (image_inner[0] + 132, image_inner[1] + 292), 0.86, header_brand, opacity=196)
    _draw_overlay_text(
        draw,
        overlay_text or news_data.get("title", ""),
        (image_inner[0] + 24, image_inner[1] + 18, image_inner[2] - 24, image_inner[3] - 18),
        theme,
    )

    text_top = image_outer[3]
    text_area = (CARD_X + IMAGE_PADDING, text_top, CARD_X + CARD_W - IMAGE_PADDING, CARD_Y + card_height - IMAGE_PADDING)
    draw.rounded_rectangle(text_area, radius=22, fill="#FFFFFF", outline=border_color, width=8)
    draw.rectangle((text_area[0], text_top, text_area[2], text_top + 36), fill="#FFFFFF")

    body_area = (text_area[0] + 24, text_area[1] + 34, text_area[2] - 24, text_area[3] - 26)
    _draw_quote_body(draw, body_text, highlight_words, body_area, theme)

    _draw_handle(draw, handle)

    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    frame_path = TEMP_DIR / f"frame_{uuid.uuid4().hex}.png"
    canvas.convert("RGB").save(frame_path, format="PNG")
    return str(frame_path)
