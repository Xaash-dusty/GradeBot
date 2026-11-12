# app/config.py
import logging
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


def setup_logging():
    """Функция инициализации логгеров"""
    SESSION_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    TIMELESS_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    MSG_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)

    # Приглушаем логи сторонних библиотек
    logging.getLogger("asyncio").setLevel(logging.WARNING)
    logging.getLogger("aiosqlite").setLevel(logging.ERROR)
    logging.getLogger("aiogram.event").setLevel(logging.WARNING)

    formatter = logging.Formatter(
        fmt="%(asctime)s - [%(name)s] - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d-%H:%M:%S",
    )

    # Консоль
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # Сессионный файл
    session_file_handler = logging.FileHandler(
        filename=SESSION_LOG_PATH, mode="w", encoding="utf-8"
    )
    session_file_handler.setLevel(logging.DEBUG)
    session_file_handler.setFormatter(formatter)
    root_logger.addHandler(session_file_handler)

    # Постоянный файл
    timeless_file_handler = logging.FileHandler(
        filename=TIMELESS_LOG_PATH, mode="a", encoding="utf-8"
    )
    timeless_file_handler.setLevel(logging.DEBUG)
    timeless_file_handler.setFormatter(formatter)
    root_logger.addHandler(timeless_file_handler)

    # Логгер истории сообщений
    msg_logger = logging.getLogger("messages")
    msg_logger.setLevel(logging.DEBUG)
    msg_logger.propagate = False

    msg_file_hndl = logging.FileHandler(
        filename=MSG_LOG_PATH, mode="a", encoding="utf-8"
    )
    msg_file_hndl.setLevel(logging.DEBUG)

    msg_formatter = logging.Formatter(
        fmt="%(asctime)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
    )
    msg_file_hndl.setFormatter(msg_formatter)
    msg_logger.addHandler(msg_file_hndl)
