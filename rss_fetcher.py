from __future__ import annotations

import html
import re
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Any

from config import NEWS_LOOKBACK_HOURS, REQUEST_TIMEOUT


RSS_SOURCES = {
    "Hürriyet": "https://www.hurriyet.com.tr/rss/anasayfa",
    "NTV": "https://www.ntv.com.tr/gundem.rss",
    "NTV Ekonomi": "https://www.ntv.com.tr/ekonomi.rss",
    "NTV Spor": "https://www.ntv.com.tr/sporskor.rss",
    "Sabah": "https://www.sabah.com.tr/rss/news.xml",
    "Sabah Ekonomi": "https://www.sabah.com.tr/rss/ekonomi.xml",
    "Milliyet": "https://www.milliyet.com.tr/rss/rssNew/gundemRss.xml",
    "CNN Türk": "https://www.cnnturk.com/feed/rss/all/news",
    "Sözcü": "https://www.sozcu.com.tr/feeds-haberler",
    "Habertürk": "https://www.haberturk.com/rss",
    "Takvim": "https://www.takvim.com.tr/rss/anasayfa.xml",
    "Yeni Şafak": "https://www.yenisafak.com/Rss",
    "TRT Haber": "https://www.trthaber.com/sondakika_articles.rss",
    "TRT Gündem": "https://www.trthaber.com/gundem_articles.rss",
    "TRT Ekonomi": "https://www.trthaber.com/ekonomi_articles.rss",
    "TRT Teknoloji": "https://www.trthaber.com/bilim_teknoloji_articles.rss",
    "A Haber": "https://www.ahaber.com.tr/rss/news.xml",
    "Ensonhaber": "https://www.ensonhaber.com/rss/ensonhaber.xml",
    "Ensonhaber Gündem": "https://www.ensonhaber.com/rss/gundem.xml",
    "Ensonhaber Ekonomi": "https://www.ensonhaber.com/rss/ekonomi.xml",
    "Ensonhaber Spor": "https://www.ensonhaber.com/rss/kralspor.xml",
}

TAG_PATTERN = re.compile(r"<[^>]+>")
IMG_PATTERN = re.compile(r"""<img[^>]+src=["']([^"']+)["']""", re.IGNORECASE)


def _import_dependencies():
    import feedparser
    import requests

    return feedparser, requests


def _strip_html(value: str) -> str:
    plain = TAG_PATTERN.sub(" ", value or "")
    return re.sub(r"\s+", " ", html.unescape(plain)).strip()


def _extract_summary(entry: dict[str, Any]) -> str:
    for key in ("summary", "description"):
        if entry.get(key):
            return _strip_html(str(entry.get(key)))

    contents = entry.get("content") or []
    if isinstance(contents, list):
        for content_item in contents:
            if isinstance(content_item, dict) and content_item.get("value"):
                return _strip_html(str(content_item["value"]))

    return ""


def _extract_image_from_html(entry: dict[str, Any]) -> str | None:
    html_candidates: list[str] = []

    for key in ("summary", "description"):
        value = entry.get(key)
        if value:
            html_candidates.append(str(value))

    contents = entry.get("content") or []
    if isinstance(contents, list):
        for content_item in contents:
            if isinstance(content_item, dict) and content_item.get("value"):
                html_candidates.append(str(content_item["value"]))

    for candidate in html_candidates:
        match = IMG_PATTERN.search(candidate)
        if match:
            return match.group(1).strip()
    return None


def _entry_datetime(entry: dict[str, Any]) -> datetime | None:
    for key in ("published_parsed", "updated_parsed"):
        value = entry.get(key)
        if value:
            return datetime(*value[:6], tzinfo=timezone.utc)

    for key in ("published", "updated"):
        raw_value = entry.get(key)
        if not raw_value:
            continue
        try:
            parsed = parsedate_to_datetime(str(raw_value))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return parsed.astimezone(timezone.utc)
        except Exception:
            continue

    return None


def _format_published(entry: dict[str, Any], published_dt: datetime | None) -> str:
    if published_dt is not None:
        return published_dt.astimezone().strftime("%Y-%m-%d %H:%M")
    return str(entry.get("published") or entry.get("updated") or "").strip()


def _extract_from_media_content(entry: dict[str, Any]) -> str | None:
    media_items = entry.get("media_content") or []
    if isinstance(media_items, list):
        for item in media_items:
            if not isinstance(item, dict):
                continue
            url = item.get("url")
            if url:
                return str(url).strip()
    return None


def _extract_from_enclosures(entry: dict[str, Any]) -> str | None:
    enclosures = entry.get("enclosures") or []
    if isinstance(enclosures, list):
        for enclosure in enclosures:
            if not isinstance(enclosure, dict):
                continue
            url = enclosure.get("href") or enclosure.get("url")
            if url:
                return str(url).strip()

    links = entry.get("links") or []
    if isinstance(links, list):
        for link in links:
            if not isinstance(link, dict):
                continue
            if str(link.get("rel", "")).lower() != "enclosure":
                continue
            url = link.get("href") or link.get("url")
            if url:
                return str(url).strip()
    return None


def _extract_from_media_thumbnail(entry: dict[str, Any]) -> str | None:
    thumbnails = entry.get("media_thumbnail") or []
    if isinstance(thumbnails, list):
        for item in thumbnails:
            if not isinstance(item, dict):
                continue
            url = item.get("url")
            if url:
                return str(url).strip()
    return None


def _extract_image_url(entry: dict[str, Any]) -> str | None:
    for extractor in (
        _extract_from_media_content,
        _extract_from_enclosures,
        _extract_from_media_thumbnail,
        _extract_image_from_html,
    ):
        image_url = extractor(entry)
        if image_url:
            return image_url
    return None


def fetch_news(source_name: str) -> list[dict[str, Any]]:
    if source_name not in RSS_SOURCES:
        raise ValueError(f"Bilinmeyen RSS kaynağı: {source_name}")

    feedparser, requests = _import_dependencies()
    response = requests.get(
        RSS_SOURCES[source_name],
        timeout=REQUEST_TIMEOUT,
        headers={"User-Agent": "Mozilla/5.0 (news-bot-gui)"},
    )
    response.raise_for_status()
    feed = feedparser.parse(response.content)

    cutoff = datetime.now(timezone.utc) - timedelta(hours=NEWS_LOOKBACK_HOURS)
    collected: list[tuple[datetime, dict[str, Any]]] = []

    for entry in getattr(feed, "entries", []):
        published_dt = _entry_datetime(entry)
        if published_dt is not None and published_dt < cutoff:
            continue

        title = _strip_html(str(entry.get("title", "") or ""))
        if not title:
            continue

        news_item = {
            "title": title,
            "summary": _extract_summary(entry),
            "image_url": _extract_image_url(entry),
            "source_url": str(entry.get("link") or entry.get("id") or "").strip(),
            "published": _format_published(entry, published_dt),
            "source_name": source_name,
        }

        sort_dt = published_dt or datetime.now(timezone.utc)
        collected.append((sort_dt, news_item))

    collected.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in collected]
