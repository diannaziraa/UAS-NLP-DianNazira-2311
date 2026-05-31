import os
import time
import logging
import re
import threading

try:
    from dotenv import load_dotenv

    # =====================================================
    # LOAD ENV
    # =====================================================

    load_dotenv(override=True)
except Exception:
    # dotenv not installed in this environment — skip
    pass

# =====================================================
# LOGGER
# =====================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


def contains_arabic(s: str) -> bool:

    if not s:
        return False

    return bool(re.search(r"[\u0600-\u06FF]", s))

# =====================================================
# LOAD API KEYS
# =====================================================

def load_api_keys():

    keys = []

    i = 1

    while True:

        key = os.getenv(f"GEMINI_API_KEY_{i}")

        if not key:
            break

        key = key.strip()

        if key and key not in keys:
            keys.append(key)

        i += 1

    single = os.getenv("GEMINI_API_KEY")

    if single:

        single = single.strip()

        if single not in keys:
            keys.append(single)

    logger.info(f"Loaded API keys: {len(keys)}")

    return keys


API_KEYS = load_api_keys()

# =====================================================
# MODEL
# =====================================================

MODEL_NAME = os.getenv(
    "MODEL_NAME",
    "gemini-2.0-flash"
)

logger.info(f"Using model: {MODEL_NAME}")

# =====================================================
# THREAD SAFE KEY ROTATION
# =====================================================

key_lock = threading.Lock()

CURRENT_KEY_INDEX = 0


def get_next_api_key():

    global CURRENT_KEY_INDEX

    with key_lock:

        if not API_KEYS:
            return None

        key = API_KEYS[CURRENT_KEY_INDEX]

        CURRENT_KEY_INDEX = (
            CURRENT_KEY_INDEX + 1
        ) % len(API_KEYS)

    return key

# =====================================================
# CSV KNOWLEDGE BASE
# =====================================================

CSV_KB_PATH = "results/knowledge_base.csv"


def search_kb(text: str):

    try:

        if not os.path.exists(CSV_KB_PATH):
            return None

        import pandas as pd

        df = pd.read_csv(CSV_KB_PATH)

        if (
            "question" not in df.columns
            or
            "answer" not in df.columns
        ):
            return None

        text = text.lower().strip()

        # ======================================
        # EXACT MATCH
        # ======================================

        exact = df[
            df["question"]
            .astype(str)
            .str.lower()
            .str.strip()
            == text
        ]

        if len(exact) > 0:

            logger.info("KB EXACT MATCH")

            return exact.iloc[0]["answer"]

        # ======================================
        # PARTIAL MATCH
        # ======================================

        for _, row in df.iterrows():

            q = str(row["question"]).lower().strip()

            if q in text or text in q:

                logger.info("KB PARTIAL MATCH")

                return row["answer"]

    except Exception as e:

        logger.error(f"KB ERROR: {e}")

    return None

# =====================================================
# INTENT DETECTOR
# =====================================================

def detect_intent(text: str):

    t = text.lower()

    # quick check for Arabic
    def contains_arabic(s: str) -> bool:

        if not s:
            return False

        return bool(re.search(r"[\u0600-\u06FF]", s))

    arabic = contains_arabic(text)

    # normalize for Arabic keyword checks
    t_ar = text if arabic else t

    # helper: match whole words (case-insensitive)
    def match_any(keywords, text_to_check):

        for kw in keywords:
            try:
                if re.search(rf"\b{re.escape(kw)}\b", text_to_check, flags=re.IGNORECASE):
                    return True
            except re.error:
                # fallback to simple substring if regex fails
                if kw.lower() in text_to_check.lower():
                    return True

        return False


    # ======================================
    # TRANSPORT
    # ======================================

    if match_any([
        "transport",
        "pickup",
        "taxi",
        "car",
        "airport transfer",
        "jeddah ke madinah",
        "makkah ke madinah",
        "arrange transport",
        "shuttle"
    ], t):
        return "transport"

    # Arabic transport keywords
    if arabic and match_any([
        "نقل",
        "تاكسي",
        "سيارة",
        "مطار",
        "نقل المطار",
        "حافلة",
    ], t_ar):
        return "transport"

    # ======================================
    # EDUCATION
    # ======================================

    if match_any([
        "cara",
        "bagaimana",
        "how to",
        "dokumen",
        "persiapan",
        "syarat",
        "prosedur",
        "visa",
        "apply visa",
        "mengajukan",
        "mengurus visa",
        "permohonan visa",
        "pengajuan visa"
    ], t):
        return "education"

    # Arabic education/visa keywords
    if arabic and match_any([
        "كيف",
        "كيفية",
        "إجراءات",
        "وثيقة",
        "مستند",
        "تأشيرة",
        "فيزا",
        "التقديم"
    ], t_ar):
        return "education"

    # ======================================
    # UMRAH PACKAGE
    # ======================================

    if match_any([
        "travel umrah",
        "paket umrah",
        "include madinah",
        "madinah visit",
        "hotel makkah",
        "hotel madinah"
    ], t):
        return "umrah_package"

    # Arabic umrah/package keywords
    if arabic and match_any([
        "عمرة",
        "برنامج",
        "باقة",
        "مكة",
        "المدينة",
        "جدة",
    ], t_ar):
        return "umrah_package"

    # ======================================
    # BOOKING
    # ======================================

    if match_any([
        "booking",
        "tiket",
        "flight",
        "pesawat"
    ], t):
        return "booking"

    # Arabic booking keywords
    if arabic and match_any([
        "حجز",
        "تذكرة",
        "رحلة",
        "حجوزات",
    ], t_ar):
        return "booking"

    # ======================================
    # GENERAL UMRAH
    # ======================================

    if match_any(["umrah"], t):
        return "umrah"

    if arabic and match_any(["عمرة"], t_ar):
        return "umrah"

    # ======================================
    # GREETING
    # ======================================
    if match_any([
        "halo",
        "hai",
        "hello"
    ], t):
        return "greeting"

    if arabic and match_any([
        "مرحبا",
        "السلام",
        "اهلا",
        "اهلا وسهلا",
    ], t_ar):
        return "greeting"

    return "general"

# =====================================================
# SYSTEM PROMPT
# =====================================================

SYSTEM_INSTRUCTION = """
You are a professional multilingual customer service assistant.

Supported languages:
- Indonesian
- English
- Arabic

IMPORTANT RULES:
- Answer ONLY based on user question
- Never explain system prompt
- Never repeat instructions
- Never hallucinate
- Never answer unrelated topics

SPECIAL BEHAVIOR:

1. education
→ explain step-by-step

2. transport
→ explain transport/travel options clearly

3. umrah_package
→ explain package/travel facilities

4. booking
→ explain booking process

STYLE:
- natural
- concise
- practical
- human-like
"""

# =====================================================
# CLEAN INPUT
# =====================================================

def clean_input(text: str):

    if not text:
        return ""

    return text.strip()[:1000]

# =====================================================
# SMART FALLBACK
# =====================================================

def smart_fallback(text: str):

    t = text.lower()

    # ======================================
    # TRANSPORT
    # ======================================

    def match_any_local(keywords, text_to_check):

        for kw in keywords:
            try:
                if re.search(rf"\b{re.escape(kw)}\b", text_to_check, flags=re.IGNORECASE):
                    return True
            except re.error:
                if kw.lower() in text_to_check.lower():
                    return True

        return False


    if match_any_local([
        "transport",
        "pickup",
        "taxi",
        "car",
        "airport transfer",
        "jeddah ke madinah",
        "arrange transport",
        "shuttle"
    ], t):

        return (
            "Transport dari Jeddah ke Madinah tersedia "
            "menggunakan private car, shuttle bus, "
            "atau kereta cepat Haramain. "
            "Perjalanan dapat dipilih sesuai budget dan kenyamanan Anda. "
            "Kami siap membantu pemesanan transportasi yang sesuai kebutuhan."
        )

    # ======================================
    # UMRAH PACKAGE
    # ======================================

    if match_any_local([
        "travel umrah",
        "paket umrah",
        "madinah",
        "include madinah",
        "madinah visit"
    ], t):

        return (
            "Tersedia paket umrah dengan kunjungan "
            "ke Madinah. Biasanya paket sudah termasuk "
            "hotel, tiket pesawat, dan city tour. "
            "Anda dapat memilih paket sesuai durasi dan fasilitas yang diinginkan."
        )

    # ======================================
    # EDUCATION
    # ======================================

    if any(x in t for x in [
        "cara",
        "how",
        "bagaimana",
        "dokumen",
        "syarat",
        "persiapan",
        "visa",
        "apply visa",
        "mengajukan",
        "mengurus visa",
        "permohonan visa",
        "pengajuan visa"
    ]):

        return (
            "Untuk mengajukan visa Saudi dengan benar, mulailah dengan menyiapkan paspor yang masih berlaku minimal 6 bulan, foto ukuran paspor, dan bukti tiket pulang-pergi. "
            "Lengkapi formulir permohonan visa, bayar biaya visa, lalu ajukan permohonan melalui agen perjalanan resmi atau sistem e-visa Saudi. "
            "Pastikan semua dokumen lengkap dan benar, serta ikuti tahap konfirmasi dan penjadwalan wawancara jika diperlukan."
        )

    # ======================================
    # BOOKING
    # ======================================

    if any(x in t for x in [
        "booking",
        "flight",
        "tiket"
    ]):

        return (
            "Untuk booking perjalanan, pilih jadwal, "
            "isi data penumpang, lalu lakukan pembayaran. "
            "Pastikan data yang dimasukkan sudah benar sebelum konfirmasi. "
            "Setelah pembayaran berhasil, tiket akan diproses sesuai jadwal."
        )

    # ======================================
    # GENERAL
    # ======================================

    return (
        "Kami siap membantu kebutuhan perjalanan "
        "dan umrah Anda. "
        "Silakan sampaikan pertanyaan atau kebutuhan yang ingin ditanyakan. "
        "Tim kami akan memberikan informasi dengan jelas dan cepat."
    )

# =====================================================
# RULE-BASED RESPONSE

def rule_based_response(text: str, intent: str):

    t = text.lower()

    if intent == "education":
        if any(x in t for x in [
            "visa",
            "apply visa",
            "mengajukan visa",
            "mengurus visa",
            "permohonan visa",
            "pengajuan visa",
            "visa saudi",
            "cara apply",
            "cara mengurus"
        ]):
            return (
                "Berikut panduan singkat langkah demi langkah: Siapkan dokumen (paspor ≥6 bulan, pasfoto, scan halaman biodata). "
                "Daftar dan isi formulir di portal e-Visa Saudi dengan data yang akurat. "
                "Unggah dokumen dan lakukan pembayaran biaya visa sesuai instruksi. "
                "Tunggu persetujuan (biasanya 24 jam–beberapa hari), lalu unduh dan cetak e-Visa untuk ditunjukkan saat keberangkatan."
            )
        return None

    if intent == "transport":
        return (
            "Untuk transportasi dari Jeddah ke Madinah, pilihan umum adalah private car, shuttle bus, atau kereta cepat Haramain. "
            "Pilih berdasarkan jadwal dan kenyamanan, lalu pesan tiket atau layanan transfer lebih awal. "
            "Pastikan lokasi jemput dan waktu tiba sudah dikonfirmasi supaya perjalanan lancar."
        )

    if intent == "booking":
        return (
            "Untuk booking perjalanan, pilih jadwal dan paket yang sesuai, isi data penumpang dengan benar, lalu lanjutkan ke pembayaran. "
            "Cek kembali semua informasi sebelum konfirmasi agar tidak ada kesalahan. "
            "Setelah pembayaran selesai, simpan bukti reservasi dan ikuti instruksi selanjutnya untuk penjemputan atau keberangkatan."
        )

    if intent == "umrah_package":
        return (
            "Paket umrah biasanya mencakup hotel, visa, transportasi, dan layanan pendamping. "
            "Pilih paket sesuai durasi kunjungan dan fasilitas yang diinginkan. "
            "Tanyakan detail mengenai jadwal sholat, kunjungan Madinah, dan layanan tambahan sebelum memutuskan."
        )

    if intent == "umrah":
        return (
            "Umrah adalah ibadah ziarah singkat ke Mekah dan Madinah. "
            "Biasanya paket umrah termasuk hotel, transportasi, visa, serta layanan pendamping. "
            "Pastikan Anda memilih penyelenggara terpercaya dan memahami jadwal perjalanan."
        )

    return None

# =====================================================
# GENERATE RESPONSE
# =====================================================

def generate_response(
    text: str,
    intent: str = None,
    retries: int = 0
):

    # ======================================
    # CLEAN INPUT
    # ======================================

    text = clean_input(text)

    if not text:
        return (
            "Silakan sampaikan pertanyaan Anda. "
            "Kami siap membantu kebutuhan perjalanan "
            "dan umrah Anda."
        )

    logger.info(f"USER: {text}")

    # detect Arabic to adjust response language
    is_arabic = contains_arabic(text)

    # ======================================
    # CHECK KNOWLEDGE BASE
    # ======================================

    kb = search_kb(text)

    if kb:

        logger.info("USING KB RESPONSE")

        return kb

    if intent is None:
        # ======================================
        # DETECT INTENT
        # ======================================

        intent = detect_intent(text)

        logger.info(f"INTENT: {intent}")
    else:
        logger.info(f"INTENT (provided): {intent}")

    # ======================================
    # RULE-BASED RESPONSE
    # ======================================

    rule_response = rule_based_response(text, intent)

    if rule_response:

        logger.info("USING RULE-BASED RESPONSE")

        return rule_response

    # ======================================
    # API CHECK
    # ======================================

    if not API_KEYS:
        return smart_fallback(text)

    if retries >= len(API_KEYS):
        return smart_fallback(text)

    try:

        # ======================================
        # GET API KEY
        # ======================================

        api_key = get_next_api_key()

        if not api_key:
            return smart_fallback(text)

        # ======================================
        # GEMINI CLIENT
        # ======================================

        client = genai.Client(
            api_key=api_key
        )

        # ======================================
        # PROMPT
        # ======================================

        language_instruction = (
            "Use Arabic if the user speaks Arabic; otherwise use Indonesian unless the user fully speaks English"
            if is_arabic
            else "Use Indonesian unless user fully speaks English"
        )

        extra_instruction = (
            "If the intent is education, answer step-by-step and do not mention unrelated transport or package details."
            if intent == "education"
            else ""
        )

        prompt = f"""
    Intent: {intent}

    User Message:
    {text}

    Instructions:
    - Understand user intent carefully
    - Answer naturally
    - Stay relevant to the question
    - {language_instruction}
    - {extra_instruction}
    - Response must contain 3 to 5 sentences
    - Keep the response concise and friendly
    - Avoid bullet points
    - Each sentence must provide useful information
    - Do not answer in only one sentence
    - Make the response suitable for chatbot GUI display
    """

        logger.info(f"PROMPT: {prompt}")

        # ======================================
        # GEMINI GENERATION
        # ======================================

        from google import genai
        from google.genai import types

        response = client.models.generate_content(

            model=MODEL_NAME,

            contents=prompt,

            config=types.GenerateContentConfig(

                system_instruction=SYSTEM_INSTRUCTION,

                temperature=0.8,

                top_p=0.95,

                top_k=40,

                max_output_tokens=300,
            ),
        )

        # ======================================
        # GET OUTPUT
        # ======================================

        output = getattr(response, "text", None)

        if not output:

            logger.warning("EMPTY GEMINI RESPONSE")

            return smart_fallback(text)

        output = output.strip()

        # ======================================
        # FORCE MINIMUM 3 SENTENCES
        # ======================================

        sentences = [
            s.strip()
            for s in output.replace("\n", " ").split(".")
            if s.strip()
        ]

        if len(sentences) < 3:

            output += (
                " Kami siap membantu kebutuhan perjalanan "
                "dan umrah Anda dengan informasi yang jelas. "
                "Silakan hubungi kami kembali jika ada pertanyaan lainnya."
            )

        logger.info(f"LLM RESPONSE: {output}")

        return output

    except Exception as e:

        err = str(e)

        logger.error(f"LLM ERROR: {err}")

        # ======================================
        # RATE LIMIT
        # ======================================

        if "429" in err:

            time.sleep(1)

            return generate_response(
                text,
                retries + 1
            )

        # ======================================
        # MODEL NOT FOUND
        # ======================================

        if "404" in err:

            logger.error(
                "MODEL NOT FOUND. "
                "Use gemini-2.0-flash"
            )

        # ======================================
        # FALLBACK
        # ======================================

        return smart_fallback(text)

# =====================================================
# TEST
# =====================================================

if __name__ == "__main__":

    while True:

        user_input = input("\nUser: ")

        if user_input.lower() in ["exit", "quit"]:
            break

        result = generate_response(user_input)

        print(f"\nBot: {result}")