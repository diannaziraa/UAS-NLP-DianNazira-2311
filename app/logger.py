import logging
import os
import sys

from app.config import LOG_DIR

# =========================================================
# Persiapan direktori log
# =========================================================
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "pipeline.log")


# =========================================================
# Paksa stdout/stderr menggunakan UTF-8 (Windows-safe)
# =========================================================
def _configure_utf8_console() -> None:
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        if stream and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                # Abaikan jika stream tidak bisa direconfigure
                pass


_configure_utf8_console()


# =========================================================
# Konfigurasi logger utama
# =========================================================
LOGGER_NAME = "voice_cs_system"
logger = logging.getLogger(LOGGER_NAME)
logger.setLevel(logging.INFO)

# Hindari duplicate handler saat uvicorn --reload aktif
if logger.hasHandlers():
    logger.handlers.clear()


# =========================================================
# Formatter
# =========================================================
formatter = logging.Formatter(
    fmt="%(asctime)s - %(levelname)s - %(message)s"
)


# =========================================================
# File Handler (UTF-8)
# =========================================================
file_handler = logging.FileHandler(
    LOG_FILE,
    encoding="utf-8",
)
file_handler.setLevel(logging.INFO)
file_handler.setFormatter(formatter)


# =========================================================
# Console Handler (UTF-8-safe)
# =========================================================
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(formatter)


# =========================================================
# Tambahkan handler ke logger
# =========================================================
logger.addHandler(file_handler)
logger.addHandler(console_handler)

# Jangan teruskan ke root logger
logger.propagate = False


# =========================================================
# Fungsi helper agar modul lain mudah mengambil logger
# =========================================================
def get_logger(name: str | None = None) -> logging.Logger:
    """
    Mengembalikan child logger dari voice_cs_system.

    Contoh:
        from app.logger import get_logger
        logger = get_logger(__name__)
    """
    if name:
        return logging.getLogger(f"{LOGGER_NAME}.{name}")
    return logger