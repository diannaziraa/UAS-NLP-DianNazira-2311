import re
import langid

# =====================================================
# NORMALIZATION MAP
# =====================================================

NORMALIZATION_MAP = {
    "umroh": "umrah",
    "mekkah": "mekah",
    "madina": "madinah",
    "jedah": "jeddah",
    "jeda": "jeddah",
    "shalat": "salat",
    "ramadan": "ramadhan",
    "gk": "tidak",
    "ga": "tidak",
    "tdk": "tidak",
}

# =====================================================
# CLEAN TEXT
# =====================================================

def clean_text(text: str) -> str:

    if not text:
        return ""

    text = text.lower()

    text = re.sub(
        r"[^\w\s\u0600-\u06FF]",
        " ",
        text
    )

    text = re.sub(
        r"\d+",
        " ",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()

# =====================================================
# NORMALIZE TEXT
# =====================================================

def normalize_text(text: str) -> str:

    if not text:
        return ""

    cleaned = clean_text(text)

    words = cleaned.split()

    normalized_words = []

    for word in words:

        normalized_word = NORMALIZATION_MAP.get(
            word,
            word
        )

        normalized_words.append(
            normalized_word
        )

    normalized = " ".join(
        normalized_words
    )

    # 🔥 SAFETY FIX
    if len(normalized.split()) < 2:
        return text

    return normalized.strip()

# =====================================================
# LANGUAGE TAGGING
# =====================================================

def language_tagging(text: str):

    if not text:
        return []

    try:

        lang, score = langid.classify(text)

    except Exception:

        lang = "unknown"
        score = 0

    mapping = {
        "id": "Indonesian",
        "en": "English",
        "ar": "Arabic"
    }

    return [{
        "text": text,
        "lang_code": lang,
        "language": mapping.get(lang, "Unknown"),
        "score": float(score)
    }]