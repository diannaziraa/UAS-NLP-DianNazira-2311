from gtts import gTTS
import time
import os

# FIX: gTTSError import yang benar
from gtts import gTTSError

from app.logger import logger


# =====================================================
# TEXT TO SPEECH
# =====================================================

def text_to_speech(text, output_path):

    """
    Convert text menjadi audio menggunakan gTTS.

    Return:
    - latency (float)
    - 0 jika gagal
    """

    try:

        # =========================
        # VALIDASI TEXT
        # =========================

        if not text or not text.strip():
            logger.error("TTS ERROR: text kosong")
            return 0

        text = text.strip()

        # =========================
        # VALIDASI OUTPUT PATH
        # =========================

        if not output_path:
            logger.error("TTS ERROR: output path kosong")
            return 0

        # =========================
        # FORCE EXTENSION
        # =========================

        if not output_path.endswith(".mp3"):
            output_path += ".mp3"

        # =========================
        # CREATE DIR
        # =========================

        output_dir = os.path.dirname(output_path)

        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        # =========================
        # START TIMER
        # =========================

        start_time = time.time()

        logger.info("Memulai generate TTS...")

        # =========================
        # GENERATE TTS
        # =========================

        try:
            tts = gTTS(
                text=text,
                lang="id",
                slow=False
            )

            tts.save(output_path)

        except gTTSError as e:
            logger.error(f"gTTS ERROR (Google API): {str(e)}")
            return 0

        # =========================
        # VALIDASI FILE
        # =========================

        if not os.path.exists(output_path):
            logger.error("TTS ERROR: file tidak ditemukan setelah save")
            return 0

        file_size = os.path.getsize(output_path)

        if file_size <= 0:
            logger.error("TTS ERROR: file audio kosong")
            return 0

        # =========================
        # LATENCY
        # =========================

        latency = time.time() - start_time

        latency = round(latency, 2)

        logger.info(f"TTS SUCCESS: {output_path}")
        logger.info(f"TTS LATENCY: {latency} sec")

        return latency

    except Exception as e:

        logger.exception(f"TTS UNKNOWN ERROR: {str(e)}")

        return 0


# =====================================================
# FIX PIPELINE COMPATIBILITY (TANPA MERUBAH LOGIC)
# =====================================================

def transcribe_text_to_speech(text: str):
    """
    Alias untuk kompatibilitas pipeline lama.
    Tidak mengubah logic utama.
    """

    return text_to_speech(text, "outputs/responses_audio/response.mp3")