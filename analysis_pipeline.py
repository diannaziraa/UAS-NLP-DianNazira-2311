import os
import time
import shutil
import pandas as pd
from jiwer import wer, cer

from app.stt import transcribe_speech_to_text
from app.llm import generate_response
from app.tts import transcribe_text_to_speech

# ======================================================
# CONFIGURATION
# ======================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATASET_DIR = os.path.join(
    BASE_DIR,
    "data",
    "corpus",
    "Audio_NLP"
)

OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")

TRANSCRIPT_DIR = os.path.join(
    OUTPUT_DIR,
    "transcripts"
)

AUDIO_RESPONSE_DIR = os.path.join(
    OUTPUT_DIR,
    "responses_audio"
)

CSV_DIR = os.path.join(
    OUTPUT_DIR,
    "csv"
)

LOG_DIR = os.path.join(
    OUTPUT_DIR,
    "logs"
)

CSV_OUTPUT_PATH = os.path.join(
    CSV_DIR,
    "hasil_pipeline.csv"
)

# ======================================================
# CREATE OUTPUT DIRECTORIES
# ======================================================

os.makedirs(TRANSCRIPT_DIR, exist_ok=True)
os.makedirs(AUDIO_RESPONSE_DIR, exist_ok=True)
os.makedirs(CSV_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

# ======================================================
# SYSTEM MODE
# ======================================================

MODE = "preserve"

# ======================================================
# NORMALIZATION
# ======================================================

def normalize_text(text: str) -> str:

    if not text:
        return ""

    text = str(text).lower().strip()

    replacements = {
        "gk": "tidak",
        "ga": "tidak",
        "nggak": "tidak",
        "aku": "saya",
        "gw": "saya",
        "yg": "yang",
        "tdk": "tidak",
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    return text

# ======================================================
# LANGUAGE TAGGING
# ======================================================

def detect_language_segments(text: str):

    if not text:
        return ""

    english_words = [
        "hello",
        "how",
        "today",
        "thank",
        "you",
        "good",
        "morning",
        "afternoon",
        "night",
        "bro",
        "please"
    ]

    arabic_words = [
        "assalamualaikum",
        "waalaikumsalam",
        "alhamdulillah",
        "insyaallah",
        "masyaallah"
    ]

    tagged_words = []

    for word in text.split():

        clean_word = word.lower()

        if clean_word in english_words:

            tagged_words.append(
                f"[EN]{word}"
            )

        elif clean_word in arabic_words:

            tagged_words.append(
                f"[AR]{word}"
            )

        else:

            tagged_words.append(
                f"[ID]{word}"
            )

    return " ".join(tagged_words)

# ======================================================
# PROCESS SINGLE AUDIO
# ======================================================

def process_audio(audio_path):

    filename = os.path.basename(audio_path)

    print("\n================================================")
    print(f"PROCESSING AUDIO : {filename}")
    print("================================================")

    start_time = time.time()

    # ==================================================
    # STT
    # ==================================================

    # FIX:
    # jangan baca audio sebagai binary
    # karena STT kamu menerima file path
    transcript_result = transcribe_speech_to_text(
        audio_path
    )

    print("\n[STT RESULT]")
    print(transcript_result)

    # ==================================================
    # HANDLE DICT RESULT
    # ==================================================

    if isinstance(transcript_result, dict):

        transcript = transcript_result.get(
            "text",
            ""
        )

    else:

        transcript = str(transcript_result)

    if not transcript or "[ERROR]" in transcript:
        transcript = "[EMPTY TRANSCRIPT]"

    # ==================================================
    # NORMALIZATION
    # ==================================================

    normalized_text = normalize_text(
        transcript
    )

    print("\n[NORMALIZED TEXT]")
    print(normalized_text)

    # ==================================================
    # TAGGING
    # ==================================================

    tagged_text = detect_language_segments(
        normalized_text
    )

    print("\n[LANGUAGE TAGGING]")
    print(tagged_text)

    # ==================================================
    # PROMPT MODE
    # ==================================================

    if MODE == "normalize":

        prompt = f"""
Jawab menggunakan Bahasa Indonesia formal dan jelas.

Input:
{normalized_text}
"""

    elif MODE == "translate":

        prompt = f"""
Translate dan jawab dalam Bahasa Indonesia.

Input:
{normalized_text}
"""

    else:

        prompt = f"""
Pertahankan pola code-switching Bahasa Indonesia, Inggris, dan Arab jika ada.

Input:
{tagged_text}
"""

    # ==================================================
    # LLM
    # ==================================================

    llm_response = generate_response(prompt)

    print("\n[LLM RESPONSE]")
    print(llm_response)

    if not llm_response or "[ERROR]" in str(llm_response):
        llm_response = "[EMPTY RESPONSE]"

    # ==================================================
    # TTS
    # ==================================================

    tts_audio_path = transcribe_text_to_speech(
        llm_response
    )

    print("\n[TTS AUDIO GENERATED]")
    print(tts_audio_path)

    # ==================================================
    # LATENCY
    # ==================================================

    latency = round(
        time.time() - start_time,
        2
    )

    print(f"\n[LATENCY] {latency} sec")

    # ==================================================
    # SAVE TRANSCRIPT
    # ==================================================

    transcript_output_path = os.path.join(
        TRANSCRIPT_DIR,
        f"{filename}.txt"
    )

    with open(
        transcript_output_path,
        "w",
        encoding="utf-8"
    ) as f:

        f.write("=== TRANSCRIPT ===\n")
        f.write(str(transcript))

        f.write("\n\n=== NORMALIZED ===\n")
        f.write(normalized_text)

        f.write("\n\n=== LANGUAGE TAGGING ===\n")
        f.write(tagged_text)

        f.write("\n\n=== LLM RESPONSE ===\n")
        f.write(str(llm_response))

    # ==================================================
    # SAVE AUDIO RESPONSE
    # ==================================================

    response_audio_output = os.path.join(
        AUDIO_RESPONSE_DIR,
        f"response_{filename.replace('.wav', '.mp3')}"
    )

    if (
        tts_audio_path
        and os.path.exists(str(tts_audio_path))
    ):

        shutil.copy(
            tts_audio_path,
            response_audio_output
        )

    # ==================================================
    # EVALUATION (SAFE)
    # ==================================================

    reference_text = normalized_text

    try:

        wer_score = round(
            wer(reference_text, str(transcript)),
            3
        )

    except:

        wer_score = None

    try:

        cer_score = round(
            cer(reference_text, str(transcript)),
            3
        )

    except:

        cer_score = None

    # ==================================================
    # RESULT
    # ==================================================

    return {

        "filename": filename,

        "mode": MODE,

        "transcript": transcript,

        "normalized_text": normalized_text,

        "language_tagging": tagged_text,

        "llm_response": llm_response,

        "latency_seconds": latency,

        "wer": wer_score,

        "cer": cer_score,

        "response_audio": response_audio_output
    }

# ======================================================
# MAIN PIPELINE
# ======================================================

all_results = []

for folder in ["A", "B"]:

    folder_path = os.path.join(
        DATASET_DIR,
        folder
    )

    if not os.path.exists(folder_path):

        print(
            f"[WARNING] Folder not found: {folder_path}"
        )

        continue

    print("\n================================================")
    print(f"SCANNING FOLDER : {folder}")
    print("================================================")

    for file in os.listdir(folder_path):

        if file.endswith(".wav"):

            audio_path = os.path.join(
                folder_path,
                file
            )

            try:

                result = process_audio(
                    audio_path
                )

                all_results.append(result)

                time.sleep(3)

            except Exception as e:

                print(
                    f"\n[ERROR] Failed processing: {file}"
                )

                print(str(e))

# ======================================================
# EXPORT CSV
# ======================================================

df = pd.DataFrame(all_results)

df.to_csv(

    CSV_OUTPUT_PATH,

    index=False,

    encoding="utf-8-sig"
)

# ======================================================
# FINAL SUMMARY
# ======================================================

print("\n================================================")
print("PIPELINE FINISHED")
print("================================================")

print(f"Total Audio Processed : {len(df)}")
print(f"CSV Saved At : {CSV_OUTPUT_PATH}")

print(df.head())