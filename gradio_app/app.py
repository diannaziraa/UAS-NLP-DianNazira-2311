import sys
import asyncio
import os
import uuid
import shutil
import csv
from datetime import datetime

import requests
import gradio as gr

# =========================================================
# Fix asyncio Windows
# =========================================================
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )

# =========================================================
# Konfigurasi
# =========================================================
API_URL = "http://127.0.0.1:8000/voice-chat"

# =========================================================
# Path Folder
# =========================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

TEMP_DIR = os.path.join(BASE_DIR, "temp")
INPUT_DIR = os.path.join(TEMP_DIR, "input")
OUTPUT_DIR = os.path.join(TEMP_DIR, "output")

CSV_DIR = os.path.join(BASE_DIR, "results")
CSV_PATH = os.path.join(CSV_DIR, "chat_history.csv")

# =========================================================
# Buat Folder
# =========================================================
os.makedirs(INPUT_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(CSV_DIR, exist_ok=True)

# =========================================================
# Function Save CSV
# =========================================================
def save_to_csv(
    transcript,
    response_text,
    input_audio,
    output_audio,
    status="success",
):
    """
    Menyimpan histori chatbot ke CSV
    """

    file_exists = os.path.isfile(CSV_PATH)

    with open(
        CSV_PATH,
        mode="a",
        newline="",
        encoding="utf-8-sig",
    ) as csvfile:

        writer = csv.writer(csvfile)

        # Header CSV
        if not file_exists:
            writer.writerow([
                "timestamp",
                "transcript",
                "response_text",
                "input_audio",
                "output_audio",
                "status",
            ])

        # Isi data
        writer.writerow([
            datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            transcript,
            response_text,
            input_audio,
            output_audio,
            status,
        ])


# =========================================================
# Function Utama
# =========================================================
def process_audio(audio_path):

    # =====================================================
    # Validasi Input
    # =====================================================
    if not audio_path:

        return (
            "Tidak ada file audio yang diupload.",
            "Silakan upload file audio terlebih dahulu.",
            None,
        )

    try:

        # =================================================
        # Validasi File Audio
        # =================================================
        if not os.path.exists(audio_path):

            return (
                "Error",
                "File audio tidak ditemukan.",
                None,
            )

        # =================================================
        # Simpan Audio User
        # =================================================
        ext = os.path.splitext(audio_path)[1]

        if not ext:
            ext = ".wav"

        input_filename = (
            f"user_input_{uuid.uuid4().hex}{ext}"
        )

        local_input_path = os.path.join(
            INPUT_DIR,
            input_filename,
        )

        shutil.copy2(
            audio_path,
            local_input_path,
        )

        # =================================================
        # Kirim Audio ke Backend
        # =================================================
        with open(local_input_path, "rb") as f:

            response = requests.post(
                API_URL,
                files={
                    "file": (
                        input_filename,
                        f,
                        "audio/wav",
                    )
                },
                timeout=180,
            )

        # =================================================
        # Validasi Response Backend
        # =================================================
        response.raise_for_status()

        result = response.json()

        # =================================================
        # Ambil Data JSON
        # =================================================
        transcript = result.get(
            "transcript",
            "",
        )

        response_text = result.get(
            "response_text",
            "",
        )

        audio_url = result.get(
            "audio_url",
            "",
        )

        # =================================================
        # Jika Backend Error
        # =================================================
        if result.get("status") == "error":

            save_to_csv(
                transcript=transcript,
                response_text=response_text,
                input_audio=local_input_path,
                output_audio="",
                status="backend_error",
            )

            return (
                "Error",
                result.get(
                    "message",
                    "Terjadi error di backend",
                ),
                None,
            )

        # =================================================
        # Jika Tidak Ada Audio AI
        # =================================================
        if not audio_url:

            save_to_csv(
                transcript=transcript,
                response_text=response_text,
                input_audio=local_input_path,
                output_audio="",
                status="no_audio",
            )

            return (
                transcript,
                response_text,
                None,
            )

        # =================================================
        # URL Absolut
        # =================================================
        if audio_url.startswith("/"):

            audio_url = (
                f"http://127.0.0.1:8000{audio_url}"
            )

        # =================================================
        # Download Audio AI
        # =================================================
        audio_response = requests.get(
            audio_url,
            timeout=180,
            stream=True,
        )

        audio_response.raise_for_status()

        # =================================================
        # Simpan Audio AI
        # =================================================
        output_filename = (
            f"ai_response_{uuid.uuid4().hex}.wav"
        )

        local_output_path = os.path.join(
            OUTPUT_DIR,
            output_filename,
        )

        with open(local_output_path, "wb") as f:

            for chunk in audio_response.iter_content(
                chunk_size=8192
            ):
                if chunk:
                    f.write(chunk)

        # =================================================
        # Validasi Audio AI
        # =================================================
        if (
            not os.path.exists(local_output_path)
            or os.path.getsize(local_output_path) == 0
        ):

            save_to_csv(
                transcript=transcript,
                response_text=response_text,
                input_audio=local_input_path,
                output_audio="",
                status="audio_failed",
            )

            return (
                transcript,
                response_text,
                None,
            )

        # =================================================
        # Save CSV
        # =================================================
        save_to_csv(
            transcript=transcript,
            response_text=response_text,
            input_audio=local_input_path,
            output_audio=local_output_path,
            status="success",
        )

        # =================================================
        # Return ke GUI
        # =================================================
        return (
            transcript,
            response_text,
            local_output_path,
        )

    # =====================================================
    # Request Error
    # =====================================================
    except requests.exceptions.RequestException as e:

        save_to_csv(
            transcript="",
            response_text=str(e),
            input_audio="",
            output_audio="",
            status="request_error",
        )

        return (
            "Error",
            f"Gagal terhubung ke backend: {e}",
            None,
        )

    # =====================================================
    # General Error
    # =====================================================
    except Exception as e:

        save_to_csv(
            transcript="",
            response_text=str(e),
            input_audio="",
            output_audio="",
            status="general_error",
        )

        return (
            "Error",
            f"Terjadi kesalahan: {e}",
            None,
        )


# =========================================================
# Interface Gradio
# =========================================================
interface = gr.Interface(

    fn=process_audio,

    inputs=gr.Audio(
        sources=["upload"],
        type="filepath",
        label="Upload File Audio",
    ),

    outputs=[

        gr.Textbox(
            label="Transcript",
            lines=4,
        ),

        gr.Textbox(
            label="AI Response",
            lines=4,
        ),

        gr.Audio(
            type="filepath",
            label="Audio Response",
            autoplay=True,
        ),
    ],

    title="Multilingual Voice Chatbot",

    description=(
        "Upload file audio dalam Bahasa Indonesia, "
        "English, atau Arabic. "
        "Sistem akan menyimpan transcript, "
        "response AI, audio input/output, "
        "dan histori chatbot ke CSV."
    ),
)

# =========================================================
# Main
# =========================================================
if __name__ == "__main__":

    interface.queue().launch(
        server_name="127.0.0.1",
        server_port=7860,
        share=False,
        show_error=True,
        inbrowser=True,
    )