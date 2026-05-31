import os
from dotenv import load_dotenv

# =========================================
# Load ENV
# =========================================

load_dotenv()

# =========================================
# Gemini Config
# =========================================

GEMINI_API_KEY = os.getenv(
    "GEMINI_API_KEY"
)

MODEL_NAME = "gemini-1.5-flash"

# =========================================
# Directory Config
# =========================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

TEMP_DIR = os.path.join(
    BASE_DIR,
    "temp"
)

LOG_DIR = os.path.join(
    BASE_DIR,
    "logs"
)

RESULTS_DIR = os.path.join(
    BASE_DIR,
    "results"
)

OUTPUT_DIR = os.path.join(
    BASE_DIR,
    "data",
    "corpus",
    "outputs"
)

# =========================================
# Create Directories
# =========================================

os.makedirs(TEMP_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(RESULTS_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)