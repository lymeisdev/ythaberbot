from __future__ import annotations

import logging
import re
import unicodedata
from collections import Counter
from typing import Any

from themes import detect_theme_name


LOGGER = logging.getLogger(__name__)
_LAST_ERROR_MESSAGE = ""

TOKEN_PATTERN = re.compile(
    r"[0-9A-Za-z\u00C7\u011E\u0130\u00D6\u015E\u00DC\u00E7\u011F\u0131\u00F6\u015F\u00FC]+"
    r"(?:['\u2019`][0-9A-Za-z\u00C7\u011E\u0130\u00D6\u015E\u00DC\u00E7\u011F\u0131\u00F6\u015F\u00FC]+)?"
)
TURKISH_UPPER_MAP = str.maketrans(
    {
        "i": "\u0130",
        "\u0131": "I",
        "\u00E7": "\u00C7",
        "\u011F": "\u011E",
        "\u00F6": "\u00D6",
        "\u015F": "\u015E",
        "\u00FC": "\u00DC",
    }
)
TURKISH_LOWER_MAP = str.maketrans(
    {
        "I": "\u0131",
        "\u0130": "i",
    }
)

STOP_WORDS = {
    "aciklama",
    "adeta",
    "ait",
    "ama",
    "ancak",
    "arada",
    "artik",
    "aslinda",
    "ayni",
    "bazi",
    "belirtti",
    "beri",
    "bile",
    "bir",
    "biraz",
    "biri",
    "birlikte",
    "biz",
    "bu",
    "buna",
    "bunda",
    "bundan",
    "bunu",
    "bunun",
    "burada",
    "butun",
    "cok",
    "cunku",
    "da",
    "daha",
    "dahi",
    "de",
    "defa",
    "degil",
    "diye",
    "dolayi",
    "en",
    "gibi",
    "gore",
    "hala",
    "hangi",
    "hem",
    "hep",
    "hepsi",
    "her",
    "hic",
    "icin",
    "ile",
    "ilgili",
    "ise",
    "iste",
    "kadar",
    "karsi",
    "kendi",
    "kez",
    "ki",
    "kim",
    "milyon",
    "mu",
    "mi",
    "nasil",
    "ne",
    "neden",
    "nerede",
    "olan",
    "olarak",
    "oldu",
    "oldugu",
    "oldugunu",
    "olur",
    "oluyor",
    "ona",
    "once",
    "onu",
    "onun",
    "orada",
    "oysa",
    "pek",
    "ragmen",
    "sadece",
    "sonra",
    "sure",
    "tabii",
    "tarafindan",
    "tum",
    "uzere",
    "ve",
    "veya",
    "var",
    "yani",
    "yer",
    "yine",
    "yok",
    "zaten",
}

GENERIC_ENTITY_WORDS = {
    "anne",
    "baba",
    "cocuk",
    "cocuklar",
    "genc",
    "gencler",
    "kadin",
    "kadinlar",
    "erkek",
    "erkekler",
    "bir",
    "bu",
    "bugun",
    "dun",
    "son",
    "olay",
    "haber",
    "detay",
    "detaylar",
    "gundem",
}

INCIDENT_KEYWORDS = {
    "dehset",
    "vahset",
    "saldir",
    "kavga",
    "dayak",
    "yaral",
    "uyari",
    "panik",
    "yangin",
    "deprem",
    "cinayet",
    "katil",
    "sok",
}
SPORTS_KEYWORDS = {
    "spor",
    "mac",
    "gol",
    "transfer",
    "lig",
    "puan",
    "futbol",
    "basketbol",
    "hakem",
    "teknik",
    "hoca",
    "kadro",
    "imza",
    "kulup",
    "form",
}
ECONOMY_KEYWORDS = {
    "dolar",
    "euro",
    "altin",
    "borsa",
    "faiz",
    "enflasyon",
    "piyasa",
    "ekonomi",
    "zam",
    "indirim",
    "banka",
    "merkez",
    "issizlik",
    "ucret",
    "maas",
}
TECH_KEYWORDS = {
    "yapay",
    "zeka",
    "teknoloji",
    "uygulama",
    "telefon",
    "robot",
    "cihaz",
    "apple",
    "google",
    "tesla",
    "meta",
    "windows",
    "android",
    "iphone",
    "yazilim",
}
MAGAZINE_KEYWORDS = {
    "magazin",
    "oyuncu",
    "sarkici",
    "dizi",
    "film",
    "ask",
    "evlilik",
    "bosanma",
    "konser",
    "unlu",
    "surpriz",
    "podyum",
    "sahne",
}
POLITICS_KEYWORDS = {
    "cumhurbaskani",
    "bakan",
    "meclis",
    "tbmm",
    "parti",
    "secim",
    "milletvekili",
    "belediye",
    "valilik",
    "bakanlik",
    "karar",
    "acikladi",
    "mesaj",
}

SOURCE_HINTS = {
    "bakanlik": "Bakanlık",
    "cumhurbaskani": "Cumhurbaşkanı",
    "emniyet": "Emniyet",
    "icisleri": "İçişleri",
    "adalet": "Adalet",
    "saglik": "Sağlık",
    "tbmm": "TBMM",
    "meclis": "Meclis",
    "mahkeme": "Mahkeme",
    "savcilik": "Savcılık",
    "fenerbahce": "Fenerbahçe",
    "galatasaray": "Galatasaray",
    "besiktas": "Beşiktaş",
    "trabzonspor": "Trabzonspor",
    "federasyon": "Federasyon",
    "merkez": "Merkez Bankası",
}

THEME_EMOJIS = {
    "Vatan Ruhu": "\U0001F4F0",
    "Spor Arena": "\u26BD",
    "Finans Ekranı": "\U0001F4C8",
    "Tekno Akış": "\U0001F916",
    "Sahne Işığı": "\u2728",
}

THEME_COMMENTS = {
    "Vatan Ruhu": [
        "Gündemin sıcak başlıklarından biri yine dikkat çekiyor.",
        "Yeni detaylar geldikçe bu başlığın daha çok konuşulması bekleniyor.",
    ],
    "Spor Arena": [
        "Spor gündeminde taşları oynatabilecek bir gelişme yaşanıyor.",
        "Saha dışındaki bu başlık, taraftarın nabzını daha da yükseltebilir.",
    ],
    "Finans Ekranı": [
        "Piyasaların bu başlığa vereceği tepki merakla izleniyor.",
        "Rakamlar kadar yorumlar da günün geri kalanında belirleyici olabilir.",
    ],
    "Tekno Akış": [
        "Teknoloji dünyasında etki alanını hızla büyütebilecek bir başlık var.",
        "Yeni gelişmenin kullanıcı tarafında nasıl yankı bulacağı merak konusu.",
    ],
    "Sahne Işığı": [
        "Magazin tarafında uzun süre konuşulabilecek bir başlık daha gündemde.",
        "Perde arkasından gelecek yeni detaylar ilgiyi daha da artırabilir.",
    ],
}

THEME_HASHTAGS = {
    "Vatan Ruhu": ["#haber", "#gündem", "#sondakika"],
    "Spor Arena": ["#spor", "#futbol", "#sondakika"],
    "Finans Ekranı": ["#ekonomi", "#finans", "#piyasa"],
    "Tekno Akış": ["#teknoloji", "#yapayzeka", "#gündem"],
    "Sahne Işığı": ["#magazin", "#güncel", "#gündem"],
}

OVERLAY_RULES = {
    "incident": [
        (("yangin",), "YANGIN PANİĞİ"),
        (("deprem",), "DEPREM ANI"),
        (("kavga",), "KAVGA BÜYÜDÜ"),
        (("saldir", "dayak", "dehset", "vahset"), "DEHŞET ANI"),
        (("uyari",), "UYARI SONRASI"),
    ],
    "sports": [
        (("transfer",), "TRANSFER SESİ"),
        (("mac",), "MAÇ ÖNCESİ"),
        (("gol",), "GOL SEVİNCİ"),
        (("ayrilik",), "AYRILIK İDDİASI"),
    ],
    "economy": [
        (("faiz",), "FAİZ GÜNDEMİ"),
        (("altin",), "ALTIN HAREKETİ"),
        (("dolar", "euro"), "KUR MESAJI"),
        (("zam",), "ZAM GÜNDEMİ"),
    ],
    "tech": [
        (("yapay", "zeka"), "YAPAY ZEKA"),
        (("telefon", "iphone"), "YENİ MODEL"),
        (("uygulama",), "YENİ ÖZELLİK"),
    ],
    "magazine": [
        (("evlilik",), "EVLİLİK SESİ"),
        (("bosanma",), "BOŞANMA İDDİASI"),
        (("ask",), "AŞK GÜNDEMİ"),
        (("surpriz",), "SÜRPRİZ ÇIKIŞ"),
    ],
    "politics": [
        (("tepki", "sert"), "SERT TEPKİ"),
        (("karar",), "KRİTİK KARAR"),
        (("mesaj", "acikla"), "KRİTİK MESAJ"),
    ],
    "general": [
        (("tepki",), "SERT TEPKİ"),
        (("karar",), "KRİTİK KARAR"),
    ],
}

TOPIC_RULES = {
    "incident": [
        (("kafe",), "Kafe Saldırısı"),
        (("sokak",), "Sokak Olayı"),
        (("trafik",), "Trafik Gerilimi"),
        (("okul",), "Okul Gerilimi"),
        (("market",), "Market Kavgası"),
        (("site",), "Site Gerilimi"),
        (("yangin",), "Yangın Paniği"),
        (("deprem",), "Deprem Gündemi"),
        (("mahkeme",), "Mahkeme Kararı"),
    ],
    "sports": [
        (("transfer",), "Transfer Hamlesi"),
        (("imza",), "İmza Gündemi"),
        (("mac",), "Maç Gecesi"),
        (("kadro",), "Kadro Kararı"),
    ],
    "economy": [
        (("faiz",), "Faiz Gündemi"),
        (("altin",), "Altın Hareketi"),
        (("dolar", "euro"), "Kur Gündemi"),
        (("borsa",), "Borsa Mesajı"),
        (("zam",), "Zam Gündemi"),
    ],
    "tech": [
        (("yapay", "zeka"), "Yapay Zeka"),
        (("telefon", "iphone"), "Yeni Model"),
        (("uygulama",), "Uygulama Hamlesi"),
        (("robot",), "Robot Gündemi"),
    ],
    "magazine": [
        (("evlilik",), "Evlilik İddiası"),
        (("bosanma",), "Boşanma Haberi"),
        (("ask",), "Aşk Gündemi"),
        (("konser",), "Konser Gecesi"),
        (("surpriz",), "Sürpriz Çıkış"),
    ],
    "politics": [
        (("karar",), "Kritik Karar"),
        (("mesaj", "acikla"), "Gündem Mesajı"),
        (("tepki",), "Sert Tepki"),
        (("meclis", "tbmm"), "Meclis Gündemi"),
    ],
    "general": [
        (("karar",), "Kritik Karar"),
        (("tepki",), "Sert Tepki"),
        (("acikla",), "Gündem Mesajı"),
    ],
}

DEFAULT_OVERLAYS = {
    "incident": ["DEHŞET ANI", "OLAY BÜYÜDÜ", "KRİTİK ANLAR"],
    "sports": ["SPOR GÜNDEMİ", "KRİTİK HAMLE", "MAÇ ÖNCESİ"],
    "economy": ["PİYASA HAREKETİ", "EKONOMİ GÜNDEMİ", "KRİTİK VERİ"],
    "tech": ["TEKNO GÜNDEM", "YENİ HAMLE", "DİJİTAL DÖNEM"],
    "magazine": ["MAGAZİN GÜNDEMİ", "SÜRPRİZ ÇIKIŞ", "SAHNE ARKASI"],
    "politics": ["KRİTİK ÇIKIŞ", "SERT TEPKİ", "GÜNDEM SÖZÜ"],
    "general": ["SON GELİŞME", "GÜNDEM BAŞLIĞI", "DİKKAT ÇEKEN"],
}

DEFAULT_TOPICS = {
    "incident": ["Saldırı Anları", "Dehşet Olayı", "Kritik Dakikalar"],
    "sports": ["Transfer Gündemi", "Maç Gecesi", "Kritik Hamle"],
    "economy": ["Ekonomi Gündemi", "Piyasa Mesajı", "Kritik Veri"],
    "tech": ["Tekno Gündem", "Yeni Model", "Dijital Hamle"],
    "magazine": ["Magazin Gündemi", "Sürpriz Gelişme", "Sahne Arkası"],
    "politics": ["Gündem Mesajı", "Kritik Çıkış", "Sert Tepki"],
    "general": ["Gündem Başlığı", "Sıcak Gelişme", "Dikkat Çeken"],
}

DEFAULT_SOURCE_LABELS = {
    "incident": ["Olayın Merkezi", "Kritik Detay", "Soru İşaretleri"],
    "sports": ["Kulüp Cephesi", "Saha Arkası", "Takım Gündemi"],
    "economy": ["Piyasa Cephesi", "Rakamlar Masada", "Ekonomi Masası"],
    "tech": ["Tekno Cephesi", "Yeni Detay", "Dijital Gündem"],
    "magazine": ["Perde Arkası", "Kulislere Göre", "Gözler Burada"],
    "politics": ["Gündem Masası", "Ankara Hattı", "Karar Masası"],
    "general": ["Detaylar Burada", "Kritik Başlık", "Gelişmenin Özü"],
}

BODY_FALLBACKS = {
    "incident": "Olayla ilgili yeni detaylar gelmeye devam ediyor.",
    "sports": "Spor gündeminde bu başlıkla ilgili hareketlilik sürüyor.",
    "economy": "Başlığın ekonomik etkileri ve yansımaları yakından izleniyor.",
    "tech": "Gelişmenin teknoloji tarafındaki etkisi dikkatle takip ediliyor.",
    "magazine": "Başlık magazin gündeminde geniş yankı uyandırmış durumda.",
    "politics": "Açıklamanın siyasi gündemde yaratacağı etki merak ediliyor.",
    "general": "Başlıkla ilgili yeni detaylar gelmeye devam ediyor.",
}

TEASER_PATTERNS = [
    r"\bdevami icin tiklay(?:in|iniz)\b",
    r"\bhaberin devami(?:ni)?(?: icin)? tiklay(?:in|iniz)\b",
    r"\bayrintilar icin tiklay(?:in|iniz)\b",
    r"\bdetaylar icin tiklay(?:in|iniz)\b",
    r"\bdevamini okumak icin tiklay(?:in|iniz)\b",
    r"\btum detaylar(?:i)?(?: haberde| yazinin devaminda)?\b",
    r"\bdetaylar haberde\b",
    r"\bdevami haberde\b",
    r"\bhaberin ayrintilari\b",
    r"\bhaberin detaylari\b",
]

TEASER_STRIP_PATTERNS = [
    r"(?:haber(?:in)?\s+)?devam[ıi](?:n[ıi])?\s+için\s+t[ıi]klay(?:[ıi]n|[ıi]n[ıi]z)",
    r"(?:ayr[ıi]nt[ıi]lar|detaylar)\s+için\s+t[ıi]klay(?:[ıi]n|[ıi]n[ıi]z)",
    r"devam[ıi]n[ıi]\s+okumak\s+için\s+t[ıi]klay(?:[ıi]n|[ıi]n[ıi]z)",
    r"t[üu]m\s+detaylar(?:[ıi])?(?:\s+haberde|\s+yaz[ıi]n[ıi]n\s+devam[ıi]nda)?",
    r"detaylar\s+haberde",
    r"devam[ıi]\s+haberde",
    r"haber(?:in)?\s+ayr[ıi]nt[ıi]lar[ıi]",
    r"haber(?:in)?\s+detaylar[ıi]",
]

TEASER_CUT_MARKERS = [
    "devamı için tıklay",
    "devami icin tiklay",
    "haberin devamı için tıklay",
    "haberin devami icin tiklay",
    "ayrıntılar için tıklay",
    "ayrintilar icin tiklay",
    "detaylar için tıklay",
    "detaylar icin tiklay",
    "devamını okumak için tıklay",
    "devamini okumak icin tiklay",
    "tüm detaylar",
    "tum detaylar",
    "detaylar haberde",
    "devamı haberde",
    "devami haberde",
    "haberin ayrıntıları",
    "haberin ayrintilari",
    "haberin detayları",
    "haberin detaylari",
]


def configure(api_key: str) -> None:
    del api_key


def get_last_error_message() -> str:
    return _LAST_ERROR_MESSAGE


def _clean_text(value: str) -> str:
    value = value.replace("\u2019", "'").replace("`", "'")
    return re.sub(r"\s+", " ", value or "").strip()


def _tokenize(value: str) -> list[str]:
    return TOKEN_PATTERN.findall(value or "")


def _turkish_upper(value: str) -> str:
    return value.translate(TURKISH_UPPER_MAP).upper()


def _turkish_lower(value: str) -> str:
    return value.translate(TURKISH_LOWER_MAP).lower()


def _normalize_keyword(word: str) -> str:
    lowered = _turkish_lower(word)
    lowered = lowered.replace("\u2019", "'").replace("`", "'")
    lowered = lowered.strip(" '\"")
    return _asciiish_text(lowered)


def _normalized_words(value: str) -> list[str]:
    return [_normalize_keyword(token) for token in _tokenize(value)]


def _sentence_split(text: str) -> list[str]:
    cleaned = _clean_text(text)
    if not cleaned:
        return []
    pieces = re.split(r"(?<=[.!?])\s+", cleaned)
    return [piece.strip() for piece in pieces if piece.strip()]


def _to_title_case(words: list[str]) -> str:
    formatted: list[str] = []
    for word in words:
        if not word:
            continue
        if word.isupper() and len(word) <= 5:
            formatted.append(word)
            continue
        lowered = _turkish_lower(word)
        formatted.append(_turkish_upper(lowered[:1]) + lowered[1:])
    return " ".join(formatted).strip()


def _word_count(value: str) -> int:
    return len(_tokenize(value))


def _contains_any(words: set[str], stems: tuple[str, ...]) -> bool:
    return any(any(word.startswith(stem) for stem in stems) for word in words)


def _match_rule(words: set[str], rules: list[tuple[tuple[str, ...], str]]) -> str | None:
    for stems, label in rules:
        if _contains_any(words, stems):
            return label
    return None


def _token_overlap_ratio(left: str, right: str) -> float:
    left_words = {word for word in _normalized_words(left) if word and word not in STOP_WORDS}
    right_words = {word for word in _normalized_words(right) if word and word not in STOP_WORDS}
    if not left_words or not right_words:
        return 0.0
    return len(left_words & right_words) / max(1, min(len(left_words), len(right_words)))


def _too_similar(left: str, right: str, threshold: float = 0.67) -> bool:
    if not left or not right:
        return False
    left_norm = _clean_text(_turkish_lower(left))
    right_norm = _clean_text(_turkish_lower(right))
    if not left_norm or not right_norm:
        return False
    if left_norm == right_norm:
        return True
    if _token_overlap_ratio(left, right) >= threshold:
        return True
    if len(_tokenize(left)) <= 3 and left_norm in right_norm:
        return True
    if len(_tokenize(right)) <= 3 and right_norm in left_norm:
        return True
    return False


def _normalize_hashtag(word: str) -> str:
    base_text = (
        word.replace("\u0131", "i")
        .replace("\u0130", "I")
        .replace("\u00E7", "c")
        .replace("\u00C7", "C")
        .replace("\u011F", "g")
        .replace("\u011E", "G")
        .replace("\u00F6", "o")
        .replace("\u00D6", "O")
        .replace("\u015F", "s")
        .replace("\u015E", "S")
        .replace("\u00FC", "u")
        .replace("\u00DC", "U")
    )
    ascii_text = unicodedata.normalize("NFKD", base_text).encode("ascii", "ignore").decode("ascii")
    ascii_text = re.sub(r"[^a-zA-Z0-9]+", "", ascii_text.lower())
    return ascii_text


def _asciiish_text(text: str) -> str:
    replacements = (
        ("\u0131", "i"),
        ("\u0130", "I"),
        ("\u00E7", "c"),
        ("\u00C7", "C"),
        ("\u011F", "g"),
        ("\u011E", "G"),
        ("\u00F6", "o"),
        ("\u00D6", "O"),
        ("\u015F", "s"),
        ("\u015E", "S"),
        ("\u00FC", "u"),
        ("\u00DC", "U"),
    )
    cleaned = text
    for source, target in replacements:
        cleaned = cleaned.replace(source, target)
    return unicodedata.normalize("NFKD", cleaned).encode("ascii", "ignore").decode("ascii").lower()


def _detect_story_kind(title: str, summary: str) -> str:
    words = set(_normalized_words(f"{title} {summary}"))
    if words & SPORTS_KEYWORDS:
        return "sports"
    if words & ECONOMY_KEYWORDS:
        return "economy"
    if words & TECH_KEYWORDS:
        return "tech"
    if words & MAGAZINE_KEYWORDS:
        return "magazine"
    if _contains_any(words, tuple(INCIDENT_KEYWORDS)):
        return "incident"
    if words & POLITICS_KEYWORDS:
        return "politics"
    return "general"


def _pick_distinct_option(options: list[str], *forbidden: str) -> str:
    blocked = [item for item in forbidden if item]
    for option in options:
        if all(not _too_similar(option, item) for item in blocked):
            return option
    return options[0]


def _pick_overlay_text(title: str, summary: str) -> str:
    story_kind = _detect_story_kind(title, summary)
    words = set(_normalized_words(f"{title} {summary}"))
    match = _match_rule(words, OVERLAY_RULES.get(story_kind, []))
    if match:
        return match

    fallback = _pick_distinct_option(DEFAULT_OVERLAYS[story_kind], title)
    if _word_count(fallback) <= 3:
        return fallback

    meaningful: list[str] = []
    for token in _tokenize(title):
        normalized = _normalize_keyword(token)
        if len(normalized) < 3 or normalized in STOP_WORDS:
            continue
        meaningful.append(_turkish_upper(token))
        if len(meaningful) >= 3:
            break
    return " ".join(meaningful).strip() or "SON GELİŞME"


def _strip_suffix(token: str) -> str:
    cleaned = token.strip(" '\".,:;!?()[]{}")
    cleaned = re.sub(r"['\u2019`].*$", "", cleaned)
    return cleaned


def _is_capitalized_token(token: str) -> bool:
    if not token:
        return False
    if token.isupper() and len(token) >= 2:
        return True
    first = token[:1]
    rest = token[1:]
    return first.isupper() and any(char.islower() for char in rest)


def _iter_entity_sequences(text: str) -> list[tuple[str, int, int]]:
    sequences: list[tuple[str, int, int]] = []
    current_words: list[str] = []
    current_start = 0
    current_end = 0

    def flush() -> None:
        nonlocal current_words, current_start, current_end
        if current_words:
            sequences.append((" ".join(current_words), current_start, current_end))
        current_words = []
        current_start = 0
        current_end = 0

    for match in re.finditer(r"\S+", text or ""):
        token = _strip_suffix(match.group(0))
        if token and _is_capitalized_token(token):
            if not current_words:
                current_words = [token]
                current_start = match.start()
                current_end = match.end()
            elif len(current_words) < 3:
                current_words.append(token)
                current_end = match.end()
            else:
                flush()
                current_words = [token]
                current_start = match.start()
                current_end = match.end()
        else:
            flush()

    flush()
    return sequences


def _clean_entity_candidate(raw: str) -> tuple[str, list[str]] | None:
    words = [_strip_suffix(piece) for piece in raw.split()]
    words = [word for word in words if word]
    if not words:
        return None

    normalized_words = [_normalize_keyword(word) for word in words]
    if not normalized_words:
        return None
    if normalized_words[0] in GENERIC_ENTITY_WORDS and len(normalized_words) == 1:
        return None
    if all(word in GENERIC_ENTITY_WORDS for word in normalized_words):
        return None

    cleaned_words: list[str] = []
    for word, normalized in zip(words, normalized_words):
        if normalized in GENERIC_ENTITY_WORDS and len(words) == 1:
            return None
        cleaned_words.append(word)

    label = _to_title_case(cleaned_words[:3]).strip()
    if not label or _word_count(label) > 3:
        return None
    return label, normalized_words[:3]


def _extract_entity_candidates(text: str) -> list[str]:
    candidates: list[str] = []
    seen: set[str] = set()
    for raw, _start, _end in _iter_entity_sequences(text):
        cleaned = _clean_entity_candidate(raw)
        if not cleaned:
            continue
        label, _normalized_words = cleaned
        key = _turkish_lower(label)
        if key in seen:
            continue
        seen.add(key)
        candidates.append(label)
    return candidates


def _pick_primary_entity(title: str, summary: str, overlay_text: str) -> str | None:
    scored: list[tuple[int, str]] = []
    for source_text, boost in ((summary, 3), (title, 1)):
        seen_in_text: set[str] = set()
        for raw, start, end in _iter_entity_sequences(source_text):
            cleaned = _clean_entity_candidate(raw)
            if not cleaned:
                continue
            candidate, normalized_words = cleaned
            key = _turkish_lower(candidate)
            if key in seen_in_text or _too_similar(candidate, overlay_text):
                continue
            seen_in_text.add(key)

            score = boost
            words = _word_count(candidate)
            if words == 2:
                score += 3
            elif words == 1:
                score += 1
            if any(word in SOURCE_HINTS for word in normalized_words):
                score += 2

            before_context = _asciiish_text(_turkish_lower(source_text[max(0, start - 32) : start]))
            after_context = _asciiish_text(_turkish_lower(source_text[end : end + 24]))
            if any(hint in before_context for hint in ("yasindaki", "adli", "isimli")):
                score += 4
            if any(hint in after_context for hint in ("ilces", "mahalles", "kent", "ilinde", "bolgesi")):
                score -= 2
            scored.append((score, candidate))

    if not scored:
        return None

    scored.sort(key=lambda item: (-item[0], item[1]))
    return scored[0][1]


def _trim_words(text: str, max_words: int) -> str:
    words = _tokenize(text)
    if len(words) <= max_words:
        return _to_title_case(words)
    return _to_title_case(words[:max_words])


def _pick_topic_label(title: str, summary: str, overlay_text: str, entity: str | None) -> str:
    story_kind = _detect_story_kind(title, summary)
    words = set(_normalized_words(f"{title} {summary}"))

    if story_kind == "sports" and entity:
        sports_title = f"{_trim_words(entity, 2)} Gündemi"
        if not _too_similar(sports_title, overlay_text):
            return sports_title

    if story_kind in {"politics", "general"} and entity and _word_count(entity) <= 2:
        political_title = f"{entity} Mesajı"
        if not _too_similar(political_title, overlay_text):
            return political_title

    match = _match_rule(words, TOPIC_RULES.get(story_kind, []))
    if match and not _too_similar(match, overlay_text):
        return match

    if entity:
        entity_title = _trim_words(entity, 2)
        if story_kind == "incident":
            entity_title = f"{entity_title} Olayı"
        elif story_kind == "economy":
            entity_title = f"{entity_title} Gündemi"
        elif story_kind == "tech":
            entity_title = f"{entity_title} Hamlesi"
        if _word_count(entity_title) <= 3 and not _too_similar(entity_title, overlay_text):
            return entity_title

    hint_text = _turkish_lower(f"{title} {summary}")
    for hint, label in SOURCE_HINTS.items():
        if hint in hint_text:
            fallback = f"{label} Gündemi"
            if _word_count(fallback) <= 3 and not _too_similar(fallback, overlay_text):
                return fallback

    return _pick_distinct_option(DEFAULT_TOPICS[story_kind], overlay_text)


def _pick_source_label(title: str, summary: str, overlay_text: str, topic_label: str, entity: str | None) -> str:
    story_kind = _detect_story_kind(title, summary)

    if entity and not _too_similar(entity, overlay_text) and not _too_similar(entity, topic_label):
        return entity

    hint_text = _turkish_lower(f"{title} {summary}")
    for hint, label in SOURCE_HINTS.items():
        if hint in hint_text and not _too_similar(label, overlay_text) and not _too_similar(label, topic_label):
            return label

    return _pick_distinct_option(DEFAULT_SOURCE_LABELS[story_kind], overlay_text, topic_label)


def _sanitize_sentence(sentence: str) -> str:
    sentence = _clean_text(sentence)
    if not sentence:
        return ""
    if "..." in sentence or "…" in sentence:
        return ""
    sentence = re.sub(r'^[\"\u201c\u201d](.{2,60}?)[\"\u201c\u201d]\s*(diye\s+)?', "", sentence, flags=re.IGNORECASE)
    lowered_sentence = _turkish_lower(sentence)
    for marker in TEASER_CUT_MARKERS:
        index = lowered_sentence.find(marker)
        if index >= 0:
            sentence = sentence[:index].strip(" ,;:-")
            lowered_sentence = _turkish_lower(sentence)
            break
    sentence = _clean_text(sentence)
    if not sentence:
        return ""
    ascii_sentence = _asciiish_text(sentence)
    teaser_hit = False
    cleaned_ascii = ascii_sentence
    for pattern in TEASER_PATTERNS:
        if re.search(pattern, cleaned_ascii, flags=re.IGNORECASE):
            teaser_hit = True
            cleaned_ascii = re.sub(pattern, " ", cleaned_ascii, flags=re.IGNORECASE)
    cleaned_ascii = re.sub(r"\s+", " ", cleaned_ascii).strip(" .,:;-")
    if teaser_hit and len(_tokenize(cleaned_ascii)) < 3:
        return ""
    if sentence[-1] not in ".!?":
        sentence += "."
    first = sentence[:1]
    if first:
        sentence = _turkish_upper(first) + sentence[1:]
    return sentence


def _collect_detail_units(summary: str) -> list[str]:
    units: list[str] = []
    seen: set[str] = set()

    def add_unit(value: str) -> None:
        candidate = _sanitize_sentence(value)
        if not candidate:
            return
        normalized = _turkish_lower(candidate)
        if normalized in seen:
            return
        seen.add(normalized)
        units.append(candidate)

    for sentence in _sentence_split(summary):
        add_unit(sentence)

    if len(units) >= 4:
        return units

    for chunk in re.split(r"[;:]", summary):
        add_unit(chunk)

    if len(units) >= 4:
        return units

    for chunk in re.split(r",", summary):
        if len(_tokenize(chunk)) < 6:
            continue
        add_unit(chunk)

    return units


def _compose_body_text(title: str, summary: str, overlay_text: str, source_label: str) -> str:
    clean_title = _clean_text(title)
    clean_summary = _clean_text(summary)
    detail_units = _collect_detail_units(clean_summary)

    selected: list[str] = []
    title_sentence = _sanitize_sentence(clean_title)
    if title_sentence and not _too_similar(title_sentence, overlay_text, threshold=0.72):
        selected.append(title_sentence)

    for candidate in detail_units:
        if not candidate:
            continue
        if _too_similar(candidate, clean_title, threshold=0.74):
            continue
        if _too_similar(candidate, overlay_text, threshold=0.74) and _word_count(candidate) <= 6:
            continue
        if _too_similar(candidate, source_label, threshold=0.8) and _word_count(candidate) <= 5:
            continue
        if selected and _too_similar(candidate, selected[-1], threshold=0.72):
            continue
        selected.append(candidate)
        if len(selected) >= 4:
            break

    if not selected:
        fallback_title = _sanitize_sentence(clean_title)
        if fallback_title:
            selected.append(fallback_title)

    return " ".join(selected[:4]).strip()


def _pick_highlights(title: str, summary: str, overlay_text: str, topic_label: str) -> list[str]:
    counter: Counter[str] = Counter()
    originals: dict[str, str] = {}
    blocked = {_normalize_keyword(word) for word in _tokenize(f"{overlay_text} {topic_label}")}

    for raw_word in _tokenize(f"{title} {summary}"):
        normalized = _normalize_keyword(raw_word)
        if (
            len(normalized) < 3
            or normalized in STOP_WORDS
            or normalized in GENERIC_ENTITY_WORDS
            or normalized in blocked
        ):
            continue
        counter[normalized] += 1
        originals.setdefault(normalized, raw_word)

    return [originals[key] for key, _count in counter.most_common(6)]


def _pick_comment(theme_name: str, seed_text: str) -> str:
    candidates = THEME_COMMENTS.get(theme_name, THEME_COMMENTS["Vatan Ruhu"])
    if not candidates:
        return ""
    index = sum(ord(char) for char in seed_text) % len(candidates)
    return candidates[index]


def _build_local_payload(title: str, summary: str) -> dict[str, Any]:
    cleaned_title = _clean_text(title)
    cleaned_summary = _clean_text(summary or title)
    if not cleaned_title:
        raise ValueError("Başlık boş.")

    overlay_text = _pick_overlay_text(cleaned_title, cleaned_summary)
    entity = _pick_primary_entity(cleaned_title, cleaned_summary, overlay_text)
    topic_label = _pick_topic_label(cleaned_title, cleaned_summary, overlay_text, entity)
    source_label = _pick_source_label(cleaned_title, cleaned_summary, overlay_text, topic_label, entity)
    body_text = _compose_body_text(cleaned_title, cleaned_summary, overlay_text, source_label)
    highlights = _pick_highlights(cleaned_title, cleaned_summary, overlay_text, topic_label)

    return {
        "overlay_text": overlay_text,
        "person_or_source": source_label,
        "body_text": body_text,
        "highlight_words": highlights,
    }


def _limit_title_length(text: str, max_length: int = 110) -> str:
    cleaned = _clean_text(text).rstrip(".!?")
    if len(cleaned) <= max_length:
        return cleaned
    trimmed = cleaned[:max_length].rstrip(" ,;:-")
    if " " in trimmed:
        trimmed = trimmed.rsplit(" ", 1)[0].rstrip(" ,;:-")
    return trimmed or cleaned[:max_length].rstrip(" ,;:-")


def _build_youtube_title(news_title: str, summary: str, ai_data: dict[str, Any]) -> str:
    body_text = _clean_text(str(ai_data.get("body_text", "") or ""))
    candidates = _sentence_split(body_text) + _sentence_split(summary) + _sentence_split(news_title)

    for candidate in candidates:
        cleaned = _sanitize_sentence(candidate).rstrip(".!?")
        if cleaned:
            return _limit_title_length(cleaned)

    return _limit_title_length(news_title or "Son gelişme")


def build_youtube_metadata(news_data: dict[str, Any], ai_data: dict[str, Any], handle: str) -> dict[str, Any]:
    news_title = str(news_data.get("title", "") or "").strip()
    summary = str(news_data.get("summary", "") or "").strip()
    source_name = str(news_data.get("source_name", "") or "").strip() or "Haber Merkezi"
    overlay_text = str(ai_data.get("overlay_text", "") or "").strip()
    youtube_title = _build_youtube_title(news_title, summary, ai_data)

    theme_name = detect_theme_name(source_name, news_title, summary)
    emoji = THEME_EMOJIS.get(theme_name, "\U0001F4F0")
    comment = _pick_comment(theme_name, news_title + summary)

    body_text = _clean_text(str(ai_data.get("body_text", "") or summary or news_title))
    summary_sentences = _sentence_split(body_text)
    filtered_sentences = [
        sentence
        for sentence in summary_sentences
        if not _too_similar(sentence, youtube_title, threshold=0.72)
        and not _too_similar(sentence, overlay_text, threshold=0.72)
    ]
    body_line = " ".join(filtered_sentences[:2]) if filtered_sentences else body_text
    if not body_line:
        story_kind = _detect_story_kind(news_title, summary)
        body_line = BODY_FALLBACKS[story_kind]

    cta_line = "\U0001F4AC Siz bu gelişme hakkında ne düşünüyorsunuz? Yorumlara yazın."
    source_line = f"\U0001F4CC Kaynak: {source_name}"
    handle_value = handle if handle.startswith("@") else "@" + handle.lstrip("@")
    handle_line = f"\U0001F4F2 {handle_value}"

    hashtags: list[str] = []
    theme_tags = THEME_HASHTAGS.get(theme_name, THEME_HASHTAGS["Vatan Ruhu"])
    for tag in theme_tags:
        if tag not in hashtags:
            hashtags.append(tag)

    for word in list(ai_data.get("highlight_words", [])):
        original = _clean_text(str(word))
        hashtag_text = re.sub(r"[^\wçğıöşüÇĞİÖŞÜ]+", "", original, flags=re.UNICODE)
        if not hashtag_text:
            continue
        hashtag = f"#{hashtag_text.lower()}"
        if hashtag not in hashtags:
            hashtags.append(hashtag)
        if len(hashtags) >= 5:
            break

    description_parts = [
        f"{emoji} {comment}",
        "",
        body_line,
        "",
        cta_line,
        source_line,
        handle_line,
        "",
        " ".join(hashtags[:5]),
    ]

    return {
        "title": youtube_title,
        "description": "\n".join(part for part in description_parts if part is not None).strip(),
        "hashtags": hashtags[:5],
        "theme_name": theme_name,
    }


def process_news(title: str, summary: str) -> dict[str, Any] | None:
    global _LAST_ERROR_MESSAGE

    try:
        payload = _build_local_payload(title=title, summary=summary)
        _LAST_ERROR_MESSAGE = ""
        return payload
    except Exception as exc:
        _LAST_ERROR_MESSAGE = str(exc) or "Yerel metin üretimi başarısız."
        LOGGER.warning("Yerel metin üretimi başarısız: %s", exc)
        return None
