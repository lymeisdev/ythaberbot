from __future__ import annotations

import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import CompositeVideoClip, ImageClip, VideoClip

from config import BOLD_FONT_PATH, FPS, VIDEO_DURATION, VIDEO_HEIGHT, VIDEO_WIDTH


def create_watermark_clip(text: str, duration: int, video_size: tuple[int, int]) -> VideoClip:
    """
    ImageMagick gerektirmeden Pillow ile watermark oluştur.
    Sol alttan sağ üste köşegen hareket.
    """
    width, height = video_size

    watermark_image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(watermark_image)

    try:
        font = ImageFont.truetype(str(BOLD_FONT_PATH), 48)
    except Exception:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    draw.text((0, 0), text, font=font, fill=(255, 255, 255, 51))
    watermark_array = np.array(watermark_image)

    def make_frame(current_time: float) -> np.ndarray:
        progress = current_time / duration if duration else 1.0
        x = int(-text_width + progress * (width + text_width))
        y = int(height - progress * (height + text_height))

        frame = np.zeros((height, width, 4), dtype=np.uint8)

        x1 = max(0, x)
        y1 = max(0, y)
        x2 = min(width, x + text_width)
        y2 = min(height, y + text_height)

        src_x1 = x1 - x
        src_y1 = y1 - y
        src_x2 = src_x1 + (x2 - x1)
        src_y2 = src_y1 + (y2 - y1)

        if x2 > x1 and y2 > y1:
            frame[y1:y2, x1:x2] = watermark_array[src_y1:src_y2, src_x1:src_x2]

        return frame[:, :, :3]

    return VideoClip(make_frame, duration=duration)


def create_video(frame_path: str, handle: str, output_path: str) -> str:
    width, height = VIDEO_WIDTH, VIDEO_HEIGHT
    duration = VIDEO_DURATION

    main_clip = None
    watermark_clip = None
    final_clip = None

    try:
        main_clip = ImageClip(frame_path).set_duration(duration)
        watermark_clip = create_watermark_clip(handle, duration, (width, height)).set_opacity(0.2)

        final_clip = CompositeVideoClip([main_clip, watermark_clip], size=(width, height))
        final_clip = final_clip.set_duration(duration)

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        final_clip.write_videofile(
            output_path,
            fps=FPS,
            codec="libx264",
            audio=False,
            verbose=False,
            logger=None,
        )

        return output_path
    finally:
        if final_clip is not None:
            final_clip.close()
        if watermark_clip is not None:
            watermark_clip.close()
        if main_clip is not None:
            main_clip.close()
