import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Проверка окружения Amvera
IS_AMVERA = bool(os.getenv("AMVERA"))
PASSWORD_SALT = os.getenv("PASSWORD_SALT")
ADMIN_ID = os.getenv("ADMIN_ID")

BOT_TOKEN = os.getenv("BOT_TOKEN")
DNEVNIK_API_TOKEN = os.getenv("DNEVNIK_API_TOKEN")
GROUP = os.getenv("GROUP_ID")
SCHOOL = os.getenv("SCHOOL_ID")
EXCLUDED_SUBJECT_IDS = os.getenv("EXCLUDED_SUBJECT_IDS")

if IS_AMVERA:
    DB_DIR = Path("/data/database.db")
    SESSION_LOG_PATH = Path("/data/logs/sessional_logs.log")
    TIMELESS_LOG_PATH = Path("/data/logs/timeless_logs.log")
    MSG_LOG_PATH = Path("/data/logs/messages_logs.log")
else:
    BASE_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
    DB_DIR = BASE_DATA_DIR / "database.db"
    SESSION_LOG_PATH = BASE_DATA_DIR / "logs" / "sessional_logs.log"
    TIMELESS_LOG_PATH = BASE_DATA_DIR / "logs" / "timeless_logs.log"
    MSG_LOG_PATH = BASE_DATA_DIR / "logs" / "messages_logs.log"
