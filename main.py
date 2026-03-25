from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
import sys
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any


def _configure_qt_plugin_paths() -> None:
    candidates: list[Path] = []

    if getattr(sys, "frozen", False):
        bundle_dir = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
        candidates.extend(
            [
                bundle_dir / "PyQt5" / "Qt5" / "plugins",
                bundle_dir / "Qt5" / "plugins",
                Path(sys.executable).resolve().parent / "PyQt5" / "Qt5" / "plugins",
            ]
        )
    else:
        project_dir = Path(__file__).resolve().parent
        candidates.append(project_dir / ".venv" / "Lib" / "site-packages" / "PyQt5" / "Qt5" / "plugins")
        for entry in sys.path:
            if not entry:
                continue
            entry_path = Path(entry)
            candidates.append(entry_path / "PyQt5" / "Qt5" / "plugins")

    for plugin_dir in candidates:
        platforms_dir = plugin_dir / "platforms"
        if not platforms_dir.exists():
            continue

        os.environ["QT_PLUGIN_PATH"] = str(plugin_dir)
        os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = str(platforms_dir)

        if platform.system() == "Windows" and hasattr(os, "add_dll_directory"):
            qt_bin_dir = plugin_dir.parent / "bin"
            if qt_bin_dir.exists():
                os.add_dll_directory(str(qt_bin_dir))
        return


_configure_qt_plugin_paths()

from PyQt5.QtCore import QThread, QTimer, Qt, pyqtSignal
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QProgressBar,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ai_writer import build_youtube_metadata
from ai_writer import get_last_error_message
from ai_writer import process_news
from config import (
    APP_TITLE,
    BASE_DIR,
    BOLD_FONT_PATH,
    DARK_THEME,
    LEFT_PANEL_WIDTH,
    OUTPUT_DIR,
    SETTINGS_PATH,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from designer import create_frame, ensure_fonts
from rss_fetcher import RSS_SOURCES, fetch_news
from themes import AUTO_THEME_LABEL, THEMES, detect_theme_name, get_theme_names
from video_maker import create_video


SETTINGS_FILE = SETTINGS_PATH
INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1F]')
TIMESTAMP_PREFIX_PATTERN = re.compile(r"^\d{8}_\d{6}(?:_\d+)?[_ -]*")


def slugify(value: str, max_words: int = 6) -> str:
    normalized = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    words = re.findall(r"[a-zA-Z0-9]+", normalized.lower())
    slug = "_".join(words[:max_words])
    return slug or "video"


def make_video_title(value: str, max_length: int = 120) -> str:
    cleaned = re.sub(r"\s+", " ", value or "").strip()
    cleaned = INVALID_FILENAME_CHARS.sub("", cleaned)
    cleaned = cleaned.rstrip(". ")
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length].rstrip()
    return cleaned or "Video"


def display_video_title(video_path: str | Path) -> str:
    stem = Path(video_path).stem
    stem = TIMESTAMP_PREFIX_PATTERN.sub("", stem)
    stem = stem.replace("_", " ").strip()
    return stem or "Video"


def build_output_stem(channel_name: str, news_title: str) -> Path:
    channel_dir = OUTPUT_DIR / slugify(channel_name, max_words=4)
    return channel_dir / make_video_title(news_title)


def ellipsize(value: str, max_chars: int) -> str:
    if len(value) <= max_chars:
        return value
    return value[: max_chars - 3].rstrip() + "..."


def format_relative_path(path: str | Path) -> str:
    path_obj = Path(path)
    try:
        return path_obj.resolve().relative_to(BASE_DIR.resolve()).as_posix()
    except Exception:
        return str(path_obj)


def get_recent_videos(hours: int = 24) -> list[tuple[datetime, Path]]:
    cutoff = datetime.now() - timedelta(hours=hours)
    recent_files: list[tuple[datetime, Path]] = []

    if not OUTPUT_DIR.exists():
        return recent_files

    for video_path in OUTPUT_DIR.rglob("*.mp4"):
        try:
            modified_at = datetime.fromtimestamp(video_path.stat().st_mtime)
        except OSError:
            continue

        if modified_at >= cutoff:
            recent_files.append((modified_at, video_path))

    recent_files.sort(key=lambda item: item[0], reverse=True)
    return recent_files


def configure_local_ffmpeg() -> bool:
    for candidate in (BASE_DIR / "ffmpeg.exe", BASE_DIR / "ffmpeg"):
        if candidate.exists():
            os.environ["IMAGEIO_FFMPEG_EXE"] = str(candidate)
            return True
    return False


def check_dependencies(parent: QWidget | None = None) -> None:
    errors: list[str] = []

    ffmpeg_found = bool(shutil.which("ffmpeg")) or configure_local_ffmpeg()
    if not ffmpeg_found:
        errors.append("FFmpeg bulunamadı. https://ffmpeg.org/download.html adresinden indirebilirsiniz.")

    if errors:
        message = "\n".join(errors)
        message += "\n\nProgram açılacak, ancak video üretimi etkilenebilir."
        QMessageBox.warning(parent, "Eksik Bagimlilik", message)


class VideoWorker(QThread):
    progress_updated = pyqtSignal(int)
    log_message = pyqtSignal(str)
    finished = pyqtSignal(int)

    def __init__(
        self,
        news_items: list[dict[str, Any]],
        channel_name: str,
        handle: str,
        theme_name: str,
    ) -> None:
        super().__init__()
        self.news_items = news_items
        self.channel_name = channel_name
        self.handle = handle
        self.theme_name = theme_name

    def run(self) -> None:
        total = len(self.news_items)
        created_count = 0

        self.log_message.emit("Yerel AI modu aktif.")

        try:
            if not ensure_fonts() or not BOLD_FONT_PATH.exists():
                self.log_message.emit("Hata: fonts/bold.ttf bulunamadı. Lütfen fonts klasörüne font ekleyin.")
                self.finished.emit(0)
                return
        except Exception as exc:
            self.log_message.emit(f"Hata: Font hazırlığı başarısız: {exc}")
            self.finished.emit(0)
            return

        for index, news_data in enumerate(self.news_items, start=1):
            if self.isInterruptionRequested():
                break

            title = str(news_data.get("title", "") or "")
            short_title = ellipsize(title, 40)
            frame_path: str | None = None

            try:
                self.log_message.emit(f"İşleniyor: {short_title}...")

                if not news_data.get("image_url"):
                    raise ValueError("Görsel bulunamadı, haber atlanıyor.")

                ai_data = process_news(title=title, summary=str(news_data.get("summary", "") or ""))
                if not ai_data:
                    last_error = get_last_error_message().strip()
                    if last_error:
                        raise ValueError(last_error)
                    raise ValueError("Yerel metin üretimi başarısız oldu.")

                current_theme_name = self.theme_name
                if current_theme_name == AUTO_THEME_LABEL:
                    current_theme_name = detect_theme_name(
                        str(news_data.get("source_name", "") or ""),
                        title,
                        str(news_data.get("summary", "") or ""),
                    )
                    self.log_message.emit(f"Tema seçildi: {current_theme_name}")

                youtube_meta = build_youtube_metadata(news_data=news_data, ai_data=ai_data, handle=self.handle)
                output_stem = build_output_stem(self.channel_name, youtube_meta["title"])

                frame_path = create_frame(
                    news_data=news_data,
                    ai_data=ai_data,
                    theme=THEMES[current_theme_name],
                    channel_name=self.channel_name,
                    handle=self.handle,
                )

                video_path = create_video(
                    frame_path=frame_path,
                    handle=self.handle,
                    output_path=str(output_stem.with_suffix(".mp4")),
                )
                self.log_message.emit(f"Video oluşturuldu: {format_relative_path(video_path)}")

                created_count += 1
            except Exception as exc:
                self.log_message.emit(f"Hata: {exc}")
            finally:
                if frame_path:
                    frame_file = Path(frame_path)
                    if frame_file.exists():
                        frame_file.unlink()

                progress = int((index / total) * 100) if total else 100
                self.progress_updated.emit(progress)

        self.finished.emit(created_count)


class NewsBotWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.worker: VideoWorker | None = None
        self.preview_cache: dict[str, dict[str, Any]] = {}

        self.setWindowTitle(APP_TITLE)
        self.resize(WINDOW_WIDTH, WINDOW_HEIGHT)
        self.setMinimumSize(WINDOW_WIDTH, WINDOW_HEIGHT)

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        self._build_ui()
        self._apply_dark_theme()
        self.load_settings()
        self.update_selected_count()
        self.refresh_recent_videos_list()
        QTimer.singleShot(0, self._apply_default_splitter_sizes)
        QTimer.singleShot(0, lambda: check_dependencies(self))

    def _build_ui(self) -> None:
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        root_layout = QHBoxLayout(central_widget)
        root_layout.setContentsMargins(16, 16, 16, 16)
        root_layout.setSpacing(16)

        left_panel = QFrame()
        left_panel.setObjectName("panel")
        left_panel.setFixedWidth(LEFT_PANEL_WIDTH)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(16, 16, 16, 16)
        left_layout.setSpacing(14)

        brand_card = QFrame()
        brand_card.setObjectName("brandCard")
        brand_layout = QVBoxLayout(brand_card)
        brand_layout.setContentsMargins(18, 18, 18, 18)
        brand_layout.setSpacing(6)

        brand_badge = QLabel("VIDEO NEWS STUDIO")
        brand_badge.setObjectName("brandBadge")
        brand_layout.addWidget(brand_badge)

        brand_title = QLabel("YTHABERBOT v1")
        brand_title.setObjectName("brandTitle")
        brand_layout.addWidget(brand_title)

        brand_subtitle = QLabel("YouTube benzeri modern haber video arayuzu")
        brand_subtitle.setWordWrap(True)
        brand_subtitle.setObjectName("brandSubtitle")
        brand_layout.addWidget(brand_subtitle)

        channel_group = QGroupBox("Kanal Bilgileri")
        channel_layout = QVBoxLayout(channel_group)
        channel_layout.setSpacing(8)
        channel_layout.addWidget(QLabel("Kanal Adi:"))
        self.channel_name_input = QLineEdit()
        self.channel_name_input.setPlaceholderText("Kanal Adim")
        channel_layout.addWidget(self.channel_name_input)
        channel_layout.addWidget(QLabel("Handle:"))
        self.handle_input = QLineEdit()
        self.handle_input.setPlaceholderText("@kanaladim")
        self.handle_input.textChanged.connect(self.on_handle_changed)
        channel_layout.addWidget(self.handle_input)

        source_group = QGroupBox("Haber Kaynağı")
        source_layout = QVBoxLayout(source_group)
        source_layout.setSpacing(8)
        source_layout.addWidget(QLabel("Kaynak Seç:"))
        self.source_combo = QComboBox()
        self.source_combo.addItems(RSS_SOURCES.keys())
        source_layout.addWidget(self.source_combo)
        self.fetch_button = QPushButton("HABERLERİ ÇEK")
        self.fetch_button.setObjectName("blueButton")
        self.fetch_button.clicked.connect(self.fetch_news_items)
        source_layout.addWidget(self.fetch_button)

        theme_group = QGroupBox("Tema Seçimi")
        theme_layout = QVBoxLayout(theme_group)
        theme_layout.setSpacing(8)
        theme_layout.addWidget(QLabel("Tema:"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(get_theme_names(include_auto=True))
        self.theme_combo.setCurrentText(AUTO_THEME_LABEL)
        theme_layout.addWidget(self.theme_combo)

        auto_info = QLabel("Otomatik Seç, habere göre uygun kategoriyi atar.")
        auto_info.setObjectName("helperText")
        auto_info.setWordWrap(True)
        theme_layout.addWidget(auto_info)

        output_label = QLabel("Output klasörü: ./output")
        output_label.setObjectName("helperText")

        self.open_output_button = QPushButton("ÇIKIŞI AÇ")
        self.open_output_button.setObjectName("blueButton")
        self.open_output_button.clicked.connect(self.open_output_folder)

        left_layout.addWidget(brand_card)
        left_layout.addWidget(channel_group)
        left_layout.addWidget(source_group)
        left_layout.addWidget(theme_group)
        left_layout.addStretch(1)
        left_layout.addWidget(output_label)
        left_layout.addWidget(self.open_output_button)

        right_panel = QFrame()
        right_panel.setObjectName("panel")
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(16, 16, 16, 16)
        right_layout.setSpacing(12)

        top_bar = QHBoxLayout()
        self.news_count_label = QLabel("Haberler (0 adet)")
        self.news_count_label.setObjectName("sectionTitle")
        top_bar.addWidget(self.news_count_label)
        top_bar.addStretch(1)
        self.select_all_button = QPushButton("Tümünü Seç")
        self.select_all_button.clicked.connect(self.select_all_news)
        top_bar.addWidget(self.select_all_button)
        self.clear_selection_button = QPushButton("Seçimi Temizle")
        self.clear_selection_button.clicked.connect(self.clear_selected_news)
        top_bar.addWidget(self.clear_selection_button)

        self.news_list = QListWidget()
        self.news_list.itemChanged.connect(self.update_selected_count)
        self.news_list.itemDoubleClicked.connect(self.show_full_title)
        self.news_list.currentItemChanged.connect(self.update_preview_panel)
        self.news_list.setSpacing(4)
        self.news_list.setMinimumHeight(300)
        self.news_list.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        preview_group = QGroupBox("Başlık Önizleme")
        preview_layout = QVBoxLayout(preview_group)
        preview_layout.setSpacing(8)

        preview_layout.addWidget(QLabel("Video Başlığı:"))
        self.video_title_preview = QTextEdit()
        self.video_title_preview.setObjectName("titlePreview")
        self.video_title_preview.setReadOnly(True)
        self.video_title_preview.setFixedHeight(80)
        preview_layout.addWidget(self.video_title_preview)

        status_bar = QHBoxLayout()
        self.selected_count_label = QLabel("Seçili: 0 haber")
        self.selected_count_label.setObjectName("helperText")
        status_bar.addWidget(self.selected_count_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        status_bar.addWidget(self.progress_bar, stretch=1)

        action_bar = QHBoxLayout()
        self.generate_video_button = QPushButton("VİDEO ÜRET")
        self.generate_video_button.setObjectName("greenButton")
        self.generate_video_button.clicked.connect(self.start_generation)
        action_bar.addWidget(self.generate_video_button)

        self.log_output = QTextEdit()
        self.log_output.setObjectName("logOutput")
        self.log_output.setReadOnly(True)
        self.log_output.setFixedHeight(110)
        self.log_output.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        recent_group = QGroupBox("Son 24 Saatte Üretilen Videolar")
        recent_layout = QVBoxLayout(recent_group)
        recent_layout.setSpacing(8)
        recent_header = QHBoxLayout()
        self.recent_videos_label = QLabel("Son 24 Saatte Üretilen Videolar (0)")
        self.recent_videos_label.setObjectName("sectionTitle")
        recent_header.addWidget(self.recent_videos_label)
        recent_header.addStretch(1)
        self.refresh_recent_videos_button = QPushButton("Listeyi Yenile")
        self.refresh_recent_videos_button.clicked.connect(self.refresh_recent_videos_list)
        recent_header.addWidget(self.refresh_recent_videos_button)
        recent_layout.addLayout(recent_header)

        self.recent_videos_list = QListWidget()
        self.recent_videos_list.setFixedHeight(100)
        self.recent_videos_list.itemDoubleClicked.connect(self.open_recent_video)
        recent_layout.addWidget(self.recent_videos_list)

        top_section = QWidget()
        top_section_layout = QVBoxLayout(top_section)
        top_section_layout.setContentsMargins(0, 0, 0, 0)
        top_section_layout.setSpacing(12)
        top_section_layout.addLayout(top_bar)
        top_section_layout.addWidget(self.news_list, stretch=1)
        top_section_layout.addLayout(status_bar)
        top_section_layout.addLayout(action_bar)

        bottom_section = QWidget()
        bottom_section_layout = QVBoxLayout(bottom_section)
        bottom_section_layout.setContentsMargins(0, 0, 0, 0)
        bottom_section_layout.setSpacing(12)
        bottom_section_layout.addWidget(preview_group)
        bottom_section_layout.addWidget(self.log_output)
        bottom_section_layout.addWidget(recent_group)

        bottom_scroll = QScrollArea()
        bottom_scroll.setWidgetResizable(True)
        bottom_scroll.setFrameShape(QFrame.NoFrame)
        bottom_scroll.setWidget(bottom_section)

        self.right_splitter = QSplitter(Qt.Vertical)
        self.right_splitter.setChildrenCollapsible(False)
        self.right_splitter.addWidget(top_section)
        self.right_splitter.addWidget(bottom_scroll)
        self.right_splitter.setStretchFactor(0, 5)
        self.right_splitter.setStretchFactor(1, 3)
        self.right_splitter.setSizes([430, 220])

        right_layout.addWidget(self.right_splitter, stretch=1)

        root_layout.addWidget(left_panel)
        root_layout.addWidget(right_panel, stretch=1)

    def _apply_default_splitter_sizes(self) -> None:
        if hasattr(self, "right_splitter"):
            self.right_splitter.setSizes([430, 220])

    def _apply_dark_theme(self) -> None:
        self.setStyleSheet(
            f"""
            QWidget {{
                background-color: {DARK_THEME['window_bg']};
                color: {DARK_THEME['text']};
                font-size: 13px;
                font-family: 'Segoe UI', 'Tahoma', sans-serif;
            }}
            QFrame#panel, QGroupBox {{
                background-color: {DARK_THEME['panel_bg']};
                border: 1px solid {DARK_THEME['border']};
                border-radius: 16px;
            }}
            QFrame#brandCard {{
                background-color: {DARK_THEME['surface_bg']};
                border: 1px solid {DARK_THEME['border']};
                border-radius: 18px;
            }}
            QLabel#brandBadge {{
                color: {DARK_THEME['accent']};
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 1px;
            }}
            QLabel#brandTitle {{
                color: {DARK_THEME['text']};
                font-size: 28px;
                font-weight: 800;
            }}
            QLabel#brandSubtitle {{
                color: {DARK_THEME['muted_text']};
                font-size: 12px;
                line-height: 1.4;
            }}
            QLabel#sectionTitle {{
                color: {DARK_THEME['text']};
                font-size: 16px;
                font-weight: 700;
            }}
            QLabel#helperText {{
                color: {DARK_THEME['muted_text']};
                font-size: 12px;
            }}
            QGroupBox {{
                margin-top: 12px;
                padding-top: 14px;
                padding-left: 8px;
                padding-right: 8px;
                padding-bottom: 8px;
                font-weight: 700;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 14px;
                padding: 0 6px;
                color: {DARK_THEME['soft_text']};
            }}
            QLineEdit, QComboBox, QListWidget, QTextEdit#titlePreview {{
                background-color: {DARK_THEME['input_bg']};
                color: {DARK_THEME['text']};
                border: 1px solid {DARK_THEME['input_border']};
                border-radius: 12px;
                padding: 10px 12px;
                selection-background-color: {DARK_THEME['list_selected']};
            }}
            QLineEdit:focus, QComboBox:focus, QListWidget:focus, QTextEdit#titlePreview:focus {{
                border: 1px solid {DARK_THEME['accent']};
            }}
            QListWidget::item {{
                background-color: transparent;
                border-radius: 10px;
                margin: 2px 0;
                padding: 10px 12px;
            }}
            QListWidget::item:hover {{
                background-color: {DARK_THEME['list_hover']};
            }}
            QListWidget::item:selected {{
                background-color: {DARK_THEME['list_selected']};
                border: 1px solid {DARK_THEME['accent']};
            }}
            QTextEdit#titlePreview {{
                color: {DARK_THEME['text']};
                font-family: 'Segoe UI', 'Tahoma', sans-serif;
                line-height: 1.45;
            }}
            QTextEdit#logOutput {{
                background-color: {DARK_THEME['log_bg']};
                color: {DARK_THEME['log_text']};
                font-family: Consolas, 'Courier New', monospace;
                border-radius: 14px;
            }}
            QPushButton {{
                border: 1px solid {DARK_THEME['border']};
                border-radius: 12px;
                padding: 10px 14px;
                font-weight: 700;
            }}
            QPushButton#blueButton {{
                background-color: {DARK_THEME['secondary_button']};
                color: {DARK_THEME['text']};
            }}
            QPushButton#blueButton:hover {{
                background-color: {DARK_THEME['secondary_button_hover']};
            }}
            QPushButton#greenButton {{
                background-color: {DARK_THEME['success_button']};
                color: white;
                border: none;
                font-size: 14px;
                font-weight: 800;
                min-width: 180px;
                padding: 12px 18px;
            }}
            QPushButton#greenButton:hover {{
                background-color: {DARK_THEME['success_button_hover']};
            }}
            QPushButton:hover {{
                border-color: {DARK_THEME['accent']};
            }}
            QComboBox::drop-down {{
                border: none;
                width: 28px;
            }}
            QComboBox QAbstractItemView {{
                background-color: {DARK_THEME['surface_bg']};
                border: 1px solid {DARK_THEME['input_border']};
                selection-background-color: {DARK_THEME['list_selected']};
                selection-color: {DARK_THEME['text']};
            }}
            QProgressBar {{
                border: 1px solid {DARK_THEME['border']};
                border-radius: 10px;
                text-align: center;
                background-color: {DARK_THEME['input_bg']};
                min-height: 18px;
            }}
            QProgressBar::chunk {{
                background-color: {DARK_THEME['accent']};
                border-radius: 9px;
            }}
            QScrollBar:vertical {{
                background: transparent;
                width: 10px;
                margin: 6px 0 6px 0;
            }}
            QScrollBar::handle:vertical {{
                background: #3a3a3a;
                border-radius: 5px;
                min-height: 24px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: #4a4a4a;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
            QLabel {{
                background: transparent;
            }}
            """
        )

    def append_log(self, message: str) -> None:
        self.log_output.append(message)
        scrollbar = self.log_output.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def _preview_cache_key(self, news_item: dict[str, Any]) -> str:
        source_url = str(news_item.get("source_url", "") or "").strip()
        title = str(news_item.get("title", "") or "").strip()
        return source_url or title

    def _build_preview_payload(self, news_item: dict[str, Any]) -> dict[str, Any] | None:
        cache_key = self._preview_cache_key(news_item)
        if cache_key in self.preview_cache:
            return self.preview_cache[cache_key]

        ai_data = process_news(
            title=str(news_item.get("title", "") or ""),
            summary=str(news_item.get("summary", "") or ""),
        )
        if not ai_data:
            return None

        payload = {
            "ai_data": ai_data,
            "youtube_meta": build_youtube_metadata(
                news_data=news_item,
                ai_data=ai_data,
                handle=self.handle_input.text().strip() or "@ythaberbot",
            ),
        }
        self.preview_cache[cache_key] = payload
        return payload

    def update_preview_panel(self, current: QListWidgetItem | None = None, previous: QListWidgetItem | None = None) -> None:
        del previous
        item = current or self.news_list.currentItem()
        if item is None:
            self.video_title_preview.clear()
            return

        news_item = item.data(Qt.UserRole) or {}
        payload = self._build_preview_payload(news_item)
        if not payload:
            self.video_title_preview.setPlainText("Önizleme oluşturulamadı.")
            return

        youtube_meta = payload["youtube_meta"]
        self.video_title_preview.setPlainText(str(youtube_meta.get("title", "")))

    def on_handle_changed(self, value: str) -> None:
        del value
        self.preview_cache.clear()
        self.update_preview_panel()

    def save_settings(self) -> None:
        settings = {
            "channel_name": self.channel_name_input.text(),
            "handle": self.handle_input.text(),
            "selected_source": self.source_combo.currentText(),
            "selected_theme": self.theme_combo.currentText(),
        }
        SETTINGS_FILE.write_text(json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8")

    def load_settings(self) -> None:
        if not SETTINGS_FILE.exists():
            return

        try:
            settings = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        except Exception:
            return

        self.channel_name_input.setText(settings.get("channel_name", ""))
        self.handle_input.setText(settings.get("handle", ""))

        source_index = self.source_combo.findText(settings.get("selected_source", ""))
        if source_index >= 0:
            self.source_combo.setCurrentIndex(source_index)

        saved_theme = settings.get("selected_theme", AUTO_THEME_LABEL)
        theme_index = self.theme_combo.findText(saved_theme)
        if theme_index >= 0:
            self.theme_combo.setCurrentIndex(theme_index)

    def open_output_folder(self) -> None:
        path = os.path.abspath(str(OUTPUT_DIR))
        os.makedirs(path, exist_ok=True)

        if platform.system() == "Windows":
            os.startfile(path)
        elif platform.system() == "Darwin":
            subprocess.run(["open", path], check=False)
        else:
            subprocess.run(["xdg-open", path], check=False)

    def refresh_recent_videos_list(self) -> None:
        recent_videos = get_recent_videos(hours=24)
        self.recent_videos_list.clear()

        for modified_at, video_path in recent_videos:
            item = QListWidgetItem(display_video_title(video_path))
            item.setToolTip(f"{modified_at.strftime('%d.%m.%Y %H:%M')}\n{format_relative_path(video_path)}")
            item.setData(Qt.UserRole, str(video_path))
            self.recent_videos_list.addItem(item)

        self.recent_videos_label.setText(f"Son 24 Saatte Uretilen Videolar ({len(recent_videos)})")

    def open_recent_video(self, item: QListWidgetItem) -> None:
        video_path = str(item.data(Qt.UserRole) or "").strip()
        if not video_path:
            return

        path_obj = Path(video_path)
        if not path_obj.exists():
            QMessageBox.warning(self, "Dosya Yok", "Seçilen video artık bulunamadı.")
            self.refresh_recent_videos_list()
            return

        if platform.system() == "Windows":
            os.startfile(str(path_obj))
        elif platform.system() == "Darwin":
            subprocess.run(["open", str(path_obj)], check=False)
        else:
            subprocess.run(["xdg-open", str(path_obj)], check=False)

    def populate_news_list(self, news_items: list[dict[str, Any]]) -> None:
        self.preview_cache.clear()
        self.news_list.blockSignals(True)
        self.news_list.clear()

        for news_item in news_items:
            full_title = str(news_item.get("title", "") or "")
            display_title = ellipsize(full_title, 70)

            item = QListWidgetItem(display_title)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsSelectable | Qt.ItemIsEnabled)
            item.setCheckState(Qt.Unchecked)
            item.setToolTip(full_title)
            item.setData(Qt.UserRole, news_item)

            if not news_item.get("image_url"):
                item.setForeground(QColor("#808080"))

            self.news_list.addItem(item)

        self.news_list.blockSignals(False)
        if self.news_list.count() > 0:
            self.news_list.setCurrentRow(0)
        else:
            self.video_title_preview.clear()
        self.news_count_label.setText(f"Haberler ({len(news_items)} adet)")
        self.update_selected_count()
        self.update_preview_panel()

    def fetch_news_items(self) -> None:
        source_name = self.source_combo.currentText()
        self.append_log(f"Kaynak seçildi: {source_name}")

        try:
            news_items = fetch_news(source_name)
            self.populate_news_list(news_items)
            self.append_log(f"Haberler çekildi: {len(news_items)} adet")
        except Exception as exc:
            self.populate_news_list([])
            self.append_log(f"Hata: Haberler çekilemedi: {exc}")
            QMessageBox.critical(self, "Hata", f"Haberler çekilemedi:\n{exc}")

    def get_checked_news(self) -> list[dict[str, Any]]:
        selected: list[dict[str, Any]] = []
        for index in range(self.news_list.count()):
            item = self.news_list.item(index)
            if item.checkState() == Qt.Checked:
                payload = item.data(Qt.UserRole)
                if payload:
                    selected.append(payload)
        return selected

    def update_selected_count(self) -> None:
        selected_count = len(self.get_checked_news())
        self.selected_count_label.setText(f"Seçili: {selected_count} haber")

    def select_all_news(self) -> None:
        for index in range(self.news_list.count()):
            self.news_list.item(index).setCheckState(Qt.Checked)
        self.update_selected_count()

    def clear_selected_news(self) -> None:
        for index in range(self.news_list.count()):
            self.news_list.item(index).setCheckState(Qt.Unchecked)
        self.update_selected_count()

    def show_full_title(self, item: QListWidgetItem) -> None:
        news_item = item.data(Qt.UserRole) or {}
        title = str(news_item.get("title", "") or item.text())
        QMessageBox.information(self, "Haber Başlığı", title)

    def _set_busy_state(self, is_busy: bool) -> None:
        self.fetch_button.setEnabled(not is_busy)
        self.generate_video_button.setEnabled(not is_busy)
        self.select_all_button.setEnabled(not is_busy)
        self.clear_selection_button.setEnabled(not is_busy)

    def start_generation(self) -> None:
        channel_name = self.channel_name_input.text().strip()
        handle = self.handle_input.text().strip()
        selected_news = self.get_checked_news()

        if not channel_name:
            QMessageBox.warning(self, "Eksik Bilgi", "Kanal adı boş olamaz.")
            return
        if not handle:
            QMessageBox.warning(self, "Eksik Bilgi", "Handle boş olamaz.")
            return
        if not selected_news:
            QMessageBox.warning(self, "Eksik Bilgi", "En az 1 haber seçmelisiniz.")
            return

        try:
            if not ensure_fonts() or not BOLD_FONT_PATH.exists():
                QMessageBox.critical(
                    self,
                    "Font Hatası",
                    "fonts/bold.ttf bulunamadı. Lütfen fonts klasörüne font ekleyin.",
                )
                return
        except Exception as exc:
            QMessageBox.critical(self, "Font Hatası", str(exc))
            return

        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self._set_busy_state(True)
        self.append_log(f"Video üretimi başladı: {len(selected_news)} haber")

        self.worker = VideoWorker(
            news_items=selected_news,
            channel_name=channel_name,
            handle=handle,
            theme_name=self.theme_combo.currentText(),
        )
        self.worker.progress_updated.connect(self.progress_bar.setValue)
        self.worker.log_message.connect(self.append_log)
        self.worker.finished.connect(self.on_video_generation_finished)
        self.worker.start()

    def on_video_generation_finished(self, created_count: int) -> None:
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(100)
        self._set_busy_state(False)
        self.refresh_recent_videos_list()
        self.append_log(f"Tamamlandı. {created_count} video kaydedildi.")

        answer = QMessageBox.question(
            self,
            "Tamamlandı",
            f"{created_count} video başarıyla kaydedildi.\nOutput klasörünü açmak ister misiniz?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        if answer == QMessageBox.Yes:
            self.open_output_folder()

        self.worker = None

    def closeEvent(self, event) -> None:  # type: ignore[override]
        self.save_settings()
        if self.worker is not None and self.worker.isRunning():
            self.worker.requestInterruption()
            self.worker.wait(1500)
        event.accept()


def main() -> int:
    app = QApplication(sys.argv)
    window = NewsBotWindow()
    window.show()
    return app.exec_()


if __name__ == "__main__":
    raise SystemExit(main())
