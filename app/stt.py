import whisper
import time
import re
import os

from app.logger import logger


# =========================================================
# MODEL CONFIG
# =========================================================

# tiny  -> sangat cepat
# base  -> cepat
# small -> balance terbaik
# medium -> lebih akurat tapi lambat

MODEL_NAME = "small"

model = None

# =========================================================
# WHISPER PROMPT
# =========================================================

WHISPER_PROMPT = """
Multilingual conversation in:
- Indonesian
- English
- Arabic

Topics:
- Umrah
- Hajj
- Saudi visa
- Makkah
- Madinah
- Jeddah
- hotel
- transport
- booking flight
- Islamic travel
- travel package

Important words:
Umrah, Hajj, Madinah, Makkah, Jeddah,
visa Saudi, booking, transport, hotel,
flight, package, travel,
عمرة, مكة, المدينة, جدة
"""

# =========================================================
# LOAD MODEL
# =========================================================

def get_model():

    global model

    if model is not None:
        return model

    logger.info(
        f"Loading Whisper model: {MODEL_NAME}"
    )

    start = time.time()

    model = whisper.load_model(
        MODEL_NAME
    )

    logger.info(
        f"Whisper loaded in "
        f"{round(time.time() - start, 2)}s"
    )

    return model

# =========================================================
# CUSTOM VOCAB
# =========================================================

CUSTOM_VOCAB = {

    # =========================================
    # UMRAH
    # =========================================

    "umroh": "umrah",
    "mekkah": "makkah",
    "meka": "makkah",
    "madina": "madinah",
    "jedah": "jeddah",
    "jadah": "jeddah",

    # =========================================
    # TRAVEL
    # =========================================

    "buking": "booking",
    "bukingin": "booking",

    "flay": "flight",
    "flyt": "flight",

    "skedul": "schedule",
    "scehdule": "schedule",

    "inklud": "include",
    "inklude": "include",

    # =========================================
    # INDONESIAN
    # =========================================

    "gk": "tidak",
    "ga": "tidak",
    "nggak": "tidak",

    # =========================================
    # COMMON MIXED LANGUAGE
    # =========================================

    "madinah visit": "visit Madinah",

    "flight ke jeddah":
        "flight ke Jeddah",

    "travel umroh":
        "travel umrah",

    # common mis-heard/mis-typed
    "menghargai": "mengatur",
    "transport": "transportasi",
}

# =========================================================
# REMOVE DUPLICATE WORDS
# =========================================================

def remove_repeated_words(text: str):

    if not text:
        return ""

    words = text.split()

    cleaned = []

    prev = None

    for word in words:

        if word != prev:
            cleaned.append(word)

        prev = word

    return " ".join(cleaned)

# =========================================================
# CLEAN TRANSCRIPT
# =========================================================

def contains_arabic(text: str) -> bool:

    if not text:
        return False

    return bool(re.search(r"[\u0600-\u06FF]", text))


def clean_transcript(text: str, language: str = None):

    if not text:
        return ""

    # =========================================
    # KEEP MULTILINGUAL CHARACTERS
    # =========================================

    text = re.sub(

        r"[^\w\s\u0600-\u06FF.,?!]",

        " ",

        text
    )

    # =========================================
    # NORMALIZE SPACE
    # =========================================

    text = re.sub(
        r"\s+",
        " ",
        text
    ).strip()

    # =========================================
    # REMOVE REPEATED LANGUAGE TOKENS
    # =========================================

    text = re.sub(
        r"(?:(?:\b(?:id|zh|en|ar|ja|ko|fr|de)\b)[\s,]*){3,}",
        " ",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(r"\s+", " ", text).strip()

    # =========================================
    # LOWERCASE
    # =========================================

    if not contains_arabic(text):
        text = text.lower()

    # =========================================
    # CUSTOM VOCAB FIX
    # =========================================

    if not contains_arabic(text):

        for wrong, correct in CUSTOM_VOCAB.items():

            text = re.sub(

                rf"\b{re.escape(wrong)}\b",

                correct,

                text,

                flags=re.IGNORECASE
            )

    # =========================================
    # REMOVE DUPLICATE WORDS
    # =========================================

    text = remove_repeated_words(text)

    # =========================================
    # CLEAN SPACE AGAIN
    # =========================================

    text = re.sub(
        r"\s+",
        " ",
        text
    ).strip()

    return text

# =========================================================
# TRANSCRIBE AUDIO
# =========================================================

def transcribe_audio(audio_path: str):

    try:

        logger.info(
            f"PROCESSING AUDIO: {audio_path}"
        )

        # =================================================
        # VALIDASI FILE
        # =================================================

        if not audio_path:
            raise ValueError("audio_path kosong")

        if not os.path.exists(audio_path):
            raise FileNotFoundError(
                f"File tidak ditemukan: {audio_path}"
            )

        whisper_model = get_model()

        start = time.time()

        # =================================================
        # TRANSCRIBE
        # =================================================

        result = whisper_model.transcribe(

            str(audio_path),

            fp16=False,

            verbose=False,

            language=None,

            task="transcribe",

            # SPEED OPTIMIZATION
            temperature=0,

            best_of=1,

            beam_size=1,

            # BETTER MULTILINGUAL
            condition_on_previous_text=False,

            initial_prompt=WHISPER_PROMPT,
        )

        # =================================================
        # VALIDASI RESULT
        # =================================================

        if not isinstance(result, dict):
            raise ValueError(
                "Whisper result bukan dictionary"
            )

        # =================================================
        # RAW TEXT
        # =================================================

        raw_text = result.get(
            "text",
            ""
        )

        if raw_text is None:
            raw_text = ""

        raw_text = str(raw_text).strip()

        # =================================================
        # CLEANING
        # =================================================

        detected_language = result.get(
            "language",
            "unknown"
        )

        cleaned_text = clean_transcript(
            raw_text,
            detected_language
        )

        # =================================================
        # LATENCY
        # =================================================

        latency = round(
            time.time() - start,
            2
        )

        # =================================================
        # LOGGING
        # =================================================

        logger.info(
            f"RAW: {raw_text}"
        )

        logger.info(
            f"CLEANED: {cleaned_text}"
        )

        logger.info(
            f"LANGUAGE: {detected_language}"
        )

        logger.info(
            f"LATENCY: {latency}s"
        )

        # =================================================
        # EMPTY CHECK
        # =================================================

        if not cleaned_text:

            logger.warning(
                "Transcript kosong"
            )

        return {

            "text": cleaned_text,

            "raw_text": raw_text,

            "language": detected_language,

            "latency": latency,
        }

    except Exception as e:

        logger.error(
            f"STT ERROR: {e}"
        )

        return {

            "text": "",

            "raw_text": "",

            "language": "unknown",

            "latency": 0,

            "error": str(e),
        }

transcribe_speech_to_text = transcribe_audio