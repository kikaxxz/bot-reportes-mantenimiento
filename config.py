import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()

TRANSCRIPTION_MODEL = "whisper-large-v3"
FINANCE_TRANSCRIPTION_MODEL = "whisper-large-v3-turbo"
REPORT_MODEL = "openai/gpt-oss-120b"

_raw_ids = os.getenv("ALLOWED_TELEGRAM_IDS", "").strip()

ALLOWED_TELEGRAM_IDS = {
    int(item.strip())
    for item in _raw_ids.split(",")
    if item.strip().isdigit()
}

if not TELEGRAM_BOT_TOKEN:
    raise RuntimeError("Falta TELEGRAM_BOT_TOKEN en el archivo .env")

if not GROQ_API_KEY:
    raise RuntimeError("Falta GROQ_API_KEY en el archivo .env")
