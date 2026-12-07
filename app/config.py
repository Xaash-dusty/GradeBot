import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(override=True)

# Проверка окружения Amvera
IS_AMVERA: bool = bool(os.getenv("AMVERA"))
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()

PASSWORD_SALT: str = os.getenv("PASSWORD_SALT")
ADMIN_ID: int = int(os.getenv("ADMIN_ID"))
ADMIN_PERSON: int = int(os.getenv("ADMIN_PERSON"))

BOT_TOKEN: str = os.getenv("BOT_TOKEN")
DNEVNIK_API_TOKEN: str = os.getenv("DNEVNIK_API_TOKEN")
GROUP: int = int(os.getenv("GROUP_ID"))
SCHOOL: int = int(os.getenv("SCHOOL_ID"))
EXCLUDED_SUBJECT_IDS: str = os.getenv("EXCLUDED_SUBJECT_IDS")

if IS_AMVERA:
    DB_DIR = Path("/data/database.db")
    TIMELESS_LOG_PATH = Path("/data/logs/timeless_logs.log")
    MSG_LOG_PATH = Path("/data/logs/messages_logs.log")
else:
    BASE_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
    DB_DIR = BASE_DATA_DIR / "database.db"
    TIMELESS_LOG_PATH = BASE_DATA_DIR / "logs" / "timeless_logs.log"
    MSG_LOG_PATH = BASE_DATA_DIR / "logs" / "messages_logs.log"
