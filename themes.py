from __future__ import annotations

import re
import unicodedata


AUTO_THEME_LABEL = "Otomatik Seç"

THEMES = {
    "Vatan Ruhu": {
        "header_bg_color": "#4B1012",
        "footer_bg_color": "#4B1012",
        "border_color": "#1B2142",
        "accent_color_1": "#D8482E",
        "accent_color_2": "#3147B9",
        "body_text_color": "#111111",
        "background_style": "vatan_ruhu",
        "category_label": "Gündem",
    },
    "Spor Arena": {
        "header_bg_color": "#0E4A25",
        "footer_bg_color": "#072615",
        "border_color": "#0B2C18",
        "accent_color_1": "#C8FF53",
        "accent_color_2": "#1DAA59",
        "headline_accent_color": "#FFD54A",
        "text_accent_primary": "#E85D04",
        "text_accent_secondary": "#1D4ED8",
        "body_text_color": "#111111",
        "background_style": "sports_field",
        "category_label": "Spor",
    },
    "Finans Ekranı": {
        "header_bg_color": "#102238",
        "footer_bg_color": "#09121E",
        "border_color": "#0C1624",
        "accent_color_1": "#F7B731",
        "accent_color_2": "#2F80ED",
        "body_text_color": "#111111",
        "background_style": "finance_board",
        "category_label": "Ekonomi",
    },
    "Tekno Akış": {
        "header_bg_color": "#081E2C",
        "footer_bg_color": "#041019",
        "border_color": "#0A2431",
        "accent_color_1": "#28D7FF",
        "accent_color_2": "#00FFA3",
        "body_text_color": "#111111",
        "background_style": "tech_grid",
        "category_label": "Teknoloji",
    },
    "Sahne Işığı": {
        "header_bg_color": "#3C1238",
        "footer_bg_color": "#190915",
        "border_color": "#2A1027",
        "accent_color_1": "#FF5CA8",
        "accent_color_2": "#FFD166",
        "body_text_color": "#111111",
        "background_style": "spotlight_stage",
        "category_label": "Magazin",
    },
}

SPORT_KEYWORDS = {
    "spor",
    "maç",
    "mac",
    "gol",
    "lig",
    "puan",
    "teknik direktör",
    "hakem",
    "fenerbahçe",
    "galatasaray",
    "beşiktaş",
    "trabzonspor",
    "uefa",
    "şampiyonlar ligi",
    "konferans ligi",
    "derbi",
    "basketbol",
    "voleybol",
    "milli takım",
    "ntv spor",
    "trt spor",
    "sporskor",
}

FINANCE_KEYWORDS = {
    "ekonomi",
    "faiz",
    "dolar",
    "euro",
    "borsa",
    "altın",
    "gümüş",
    "kripto",
    "enflasyon",
    "merkez bankası",
    "işsizlik",
    "petrol",
    "vergi",
    "yatırım",
    "finans",
    "bankacılık",
    "konut",
    "piyasa",
    "mevduat",
    "kredi",
}

TECH_KEYWORDS = {
    "teknoloji",
    "yapay zeka",
    "uygulama",
    "telefon",
    "mobil",
    "sosyal medya",
    "internet",
    "yazılım",
    "siber",
    "oyun",
    "robot",
    "bilim",
    "veri",
    "çip",
    "chip",
    "apple",
    "google",
    "microsoft",
    "tesla",
    "meta",
}

MAGAZINE_KEYWORDS = {
    "magazin",
    "ünlü",
    "unlu",
    "oyuncu",
    "şarkıcı",
    "sarkici",
    "dizi",
    "film",
    "festival",
    "kırmızı halı",
    "kirmizi hali",
    "konser",
    "ilişki",
    "iliski",
    "evlilik",
    "aşk",
    "ask",
    "survivor",
    "show",
    "moda",
}


def get_theme_names(include_auto: bool = False) -> list[str]:
    names = list(THEMES.keys())
    if include_auto:
        return [AUTO_THEME_LABEL, *names]
    return names


def _normalize_text(value: str) -> str:
    cleaned = unicodedata.normalize("NFKD", (value or "").lower()).encode("ascii", "ignore").decode("ascii")
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


def _has_keyword(text: str, keywords: set[str]) -> bool:
    padded_text = f" {text} "
    for keyword in keywords:
        normalized_keyword = _normalize_text(keyword)
        if " " in normalized_keyword:
            if f" {normalized_keyword} " in padded_text:
                return True
        else:
            if re.search(rf"(?<![a-z0-9]){re.escape(normalized_keyword)}(?![a-z0-9])", text):
                return True
    return False


def detect_theme_name(source_name: str, title: str, summary: str) -> str:
    source = _normalize_text(source_name)
    text = _normalize_text(f"{source_name} {title} {summary}")

    if _has_keyword(source, SPORT_KEYWORDS) or _has_keyword(text, SPORT_KEYWORDS):
        return "Spor Arena"
    if _has_keyword(source, FINANCE_KEYWORDS) or _has_keyword(text, FINANCE_KEYWORDS):
        return "Finans Ekranı"
    if _has_keyword(source, TECH_KEYWORDS) or _has_keyword(text, TECH_KEYWORDS):
        return "Tekno Akış"
    if _has_keyword(source, MAGAZINE_KEYWORDS) or _has_keyword(text, MAGAZINE_KEYWORDS):
        return "Sahne Işığı"
    return "Vatan Ruhu"
