import logging
from logging.handlers import RotatingFileHandler

from app.config import LOG_LEVEL, MSG_LOG_PATH, TIMELESS_LOG_PATH


def setup_logging():
    """Функция инициализации логгеров"""
    TIMELESS_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    numeric_level = getattr(logging, LOG_LEVEL, logging.INFO)

    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    # Приглушаем логи сторонних библиотек
    logging.getLogger("asyncio").setLevel(logging.WARNING)
    logging.getLogger("aiosqlite").setLevel(logging.ERROR)
    logging.getLogger("aiogram.event").setLevel(logging.WARNING)
    logging.getLogger("aiogram").setLevel(logging.WARNING)
    logging.getLogger("aiohttp").setLevel(logging.WARNING)

    formatter = logging.Formatter(
        fmt="%(asctime)s - [%(name)s] - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d-%H:%M:%S",
    )

    # Консоль
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # Постоянный файл
    timeless_file_handler = RotatingFileHandler(
        filename=TIMELESS_LOG_PATH,
        maxBytes=3 * 1024 * 1024,
        backupCount=2,
        encoding="utf-8",
    )
    timeless_file_handler.setLevel(logging.DEBUG)
    timeless_file_handler.setFormatter(formatter)
    root_logger.addHandler(timeless_file_handler)

    # Логгер истории сообщений
    msg_logger = logging.getLogger("messages")
    msg_logger.setLevel(logging.DEBUG)
    msg_logger.propagate = False

    msg_file_hndl = RotatingFileHandler(
        filename=MSG_LOG_PATH,
        maxBytes=3 * 1024 * 1024,
        backupCount=2,
        encoding="utf-8",
    )
    msg_file_hndl.setLevel(logging.DEBUG)

    msg_formatter = logging.Formatter(
        fmt="%(asctime)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
    )
    msg_file_hndl.setFormatter(msg_formatter)
    msg_logger.addHandler(msg_file_hndl)
