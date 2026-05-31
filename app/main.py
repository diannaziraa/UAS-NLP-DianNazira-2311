from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, JSONResponse

import os
import shutil
import time
import uuid
import pandas as pd
from datetime import datetime

from app.stt import transcribe_audio
from app.preprocessing import normalize_text, language_tagging
from app.llm import generate_response, search_kb, detect_intent
from app.tts import text_to_speech
from app.config import TEMP_DIR
from app.logger import logger

# =====================================================
# FASTAPI
# =====================================================

app = FastAPI(
    title="Voice CS System API",
    version="1.0.0"
)

# =====================================================
# PATH
# =====================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

os.makedirs(TEMP_DIR, exist_ok=True)

RESULT_DIR = os.path.join(BASE_DIR, "results")
os.makedirs(RESULT_DIR, exist_ok=True)

CSV_PATH = os.path.join(
    RESULT_DIR,
    "chat_history.csv"
)

# =====================================================
# ROOT
# =====================================================

@app.get("/")
async def root():
    return {
        "status": "success",
        "message": "Voice CS System API running"
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}

# =====================================================
# AUDIO ENDPOINT
# =====================================================

@app.get("/audio/{filename}")
async def get_audio(filename: str):

    file_path = os.path.join(
        TEMP_DIR,
        filename
    )

    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=404,
            detail="Audio not found"
        )

    if os.path.getsize(file_path) == 0:
        raise HTTPException(
            status_code=500,
            detail="Audio file kosong"
        )

    return FileResponse(
        path=file_path,
        media_type="audio/mpeg",
        filename=filename
    )

# =====================================================
# SAVE CSV
# =====================================================

def save_to_csv(data: dict):

    df_new = pd.DataFrame([data])

    if not os.path.exists(CSV_PATH):

        df_new.to_csv(
            CSV_PATH,
            index=False,
            encoding="utf-8-sig"
        )

    else:

        df_old = pd.read_csv(CSV_PATH)

        df = pd.concat(
            [df_old, df_new],
            ignore_index=True
        )

        df.to_csv(
            CSV_PATH,
            index=False,
            encoding="utf-8-sig"
        )

# =====================================================
# VOICE CHAT
# =====================================================

@app.post("/voice-chat")
async def voice_chat(file: UploadFile = File(...)):

    total_start = time.time()

    temp_audio = None

    try:

        # =================================================
        # VALIDATION
        # =================================================

        if not file.filename:
            raise HTTPException(
                status_code=400,
                detail="No file uploaded"
            )

        if (
            file.content_type
            and
            not file.content_type.startswith("audio/")
        ):
            raise HTTPException(
                status_code=400,
                detail="File harus audio"
            )

        # =================================================
        # SAVE AUDIO
        # =================================================

        temp_audio = os.path.join(
            TEMP_DIR,
            f"{uuid.uuid4()}.wav"
        )

        with open(temp_audio, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        logger.info(f"AUDIO SAVED: {temp_audio}")

        # =================================================
        # STT
        # =================================================

        stt_start = time.time()

        stt_result = transcribe_audio(temp_audio)

        stt_latency = time.time() - stt_start

        if not stt_result:
            raise Exception("STT gagal")

        transcript = stt_result.get(
            "text",
            ""
        ).strip()

        language = stt_result.get(
            "language",
            "unknown"
        )

        logger.info(f"RAW STT: {transcript}")

        if not transcript:
            raise Exception("Transcript kosong")

        # =================================================
        # NORMALIZATION
        # =================================================

        try:

            normalized = normalize_text(transcript)

            logger.info(
                f"NORMALIZED: {normalized}"
            )

            # kalau normalization jelek
            if (
                not normalized
                or
                len(normalized) < 3
            ):
                normalized = transcript

        except Exception as e:

            logger.error(
                f"NORMALIZE ERROR: {e}"
            )

            normalized = transcript

        # =================================================
        # LANGUAGE TAGGING
        # =================================================

        tagged = language_tagging(normalized)

        # =================================================
        # INTENT
        # =================================================

        intent = detect_intent(normalized)

        logger.info(f"INTENT: {intent}")

        # =================================================
        # KB FIRST
        # =================================================

        kb_answer = search_kb(normalized)

        if kb_answer:

            logger.info("KB HIT")

            response_text = kb_answer

            llm_latency = 0.0

        else:

            logger.info("USING LLM")

            llm_input = f"""
Intent: {intent}

User:
{normalized}
"""

            llm_start = time.time()

            response_text = generate_response(
                normalized,
                intent=intent
            )

            llm_latency = (
                time.time() - llm_start
            )

        # =================================================
        # EMPTY RESPONSE FIX
        # =================================================

        if not response_text:
            response_text = (
                "Maaf, saya belum bisa memahami pertanyaan Anda."
            )

        response_text = response_text.strip()

        logger.info(
            f"FINAL RESPONSE: {response_text}"
        )

        # =================================================
        # TTS
        # =================================================

        output_filename = (
            f"response_{uuid.uuid4()}.mp3"
        )

        output_audio = os.path.join(
            TEMP_DIR,
            output_filename
        )

        tts_start = time.time()

        text_to_speech(
            response_text,
            output_audio
        )

        tts_latency = (
            time.time() - tts_start
        )

        # =================================================
        # AUDIO VALIDATION FIX
        # =================================================

        if not os.path.exists(output_audio):

            raise Exception(
                "Audio output gagal dibuat"
            )

        if os.path.getsize(output_audio) == 0:

            raise Exception(
                "Audio output kosong"
            )

        # =================================================
        # TOTAL LATENCY
        # =================================================

        total_latency = (
            time.time() - total_start
        )

        # =================================================
        # SAVE CSV
        # =================================================

        save_to_csv({

            "timestamp":
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),

            "audio_file":
                file.filename,

            "language":
                language,

            "transcript":
                transcript,

            "normalized":
                normalized,

            "intent":
                intent,

            "response_text":
                response_text,

            "output_audio":
                output_filename,

            "stt_latency":
                round(stt_latency, 2),

            "llm_latency":
                round(llm_latency, 2),

            "tts_latency":
                round(tts_latency, 2),

            "total_latency":
                round(total_latency, 2),

            "status":
                "success"
        })

        # =================================================
        # RESPONSE
        # =================================================

        return JSONResponse({

            "status": "success",

            "transcript":
                transcript,

            "normalized":
                normalized,

            "intent":
                intent,

            "language":
                language,

            "language_tagging":
                tagged,

            "response_text":
                response_text,

            "audio_file":
                output_filename,

            "audio_url":
                f"http://127.0.0.1:8000/audio/{output_filename}",

            "stt_latency":
                round(stt_latency, 2),

            "llm_latency":
                round(llm_latency, 2),

            "tts_latency":
                round(tts_latency, 2),

            "total_latency":
                round(total_latency, 2)
        })

    except HTTPException as e:

        logger.error(f"HTTP ERROR: {e.detail}")

        return JSONResponse(
            status_code=e.status_code,
            content={
                "status": "error",
                "message": e.detail
            }
        )

    except Exception as e:

        logger.exception(f"VOICE CHAT ERROR: {e}")

        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": str(e)
            }
        )

    finally:

        try:

            if (
                temp_audio
                and
                os.path.exists(temp_audio)
            ):
                os.remove(temp_audio)

        except:
            pass

        try:
            await file.close()
        except:
            pass