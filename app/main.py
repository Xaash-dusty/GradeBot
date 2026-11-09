import asyncio
import logging
import os
from pathlib import Path

import aiosqlite
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from dotenv import load_dotenv

from app.database.initialization import init_db
from app.handlers.admin_control import router as admin_router
from app.handlers.common import router as common_router
from app.handlers.fallbacks import router as fallbacks_router
from app.handlers.marks import router as marks_router
from app.handlers.profile import router as profile_router
from app.handlers.works import router as works_router
from app.middlewares.auth_mw import AuthMiddleware
from app.middlewares.user_outer_mw import UserSessionOuterMiddleware
from app.state_handlers.check_password import router as password_сhecking_router
from app.state_handlers.class_subject import router as class_subject_router
from app.state_handlers.personal_subject import router as personal_subject_router
from app.updater import auto_update_db

# 1. ---------------- Логеры ------------------

root_logger = logging.getLogger()
root_logger.setLevel(logging.DEBUG)

logging.getLogger("asyncio").setLevel(logging.WARNING)
logging.getLogger("aiosqlite").setLevel(logging.ERROR)
logging.getLogger("aiogram.event").setLevel(logging.WARNING)

formatter = logging.Formatter(
    fmt="%(asctime)s - [%(name)s] - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d-%H:%M:%S",
)

console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(formatter)

session_log_path = (
    Path(__file__).resolve().parent.parent / "data" / "logs" / "sessional_logs.log"
)
session_file_handler = logging.FileHandler(
    filename=session_log_path, mode="w", encoding="utf-8"
)
session_file_handler.setLevel(logging.DEBUG)
session_file_handler.setFormatter(formatter)


timeless_log_path = (
    Path(__file__).resolve().parent.parent / "data" / "logs" / "timeless_logs.log"
)
timeless_file_handler = logging.FileHandler(
    filename=timeless_log_path, mode="a", encoding="utf-8"
)
timeless_file_handler.setLevel(logging.DEBUG)
timeless_file_handler.setFormatter(formatter)


root_logger.addHandler(console_handler)
root_logger.addHandler(session_file_handler)
root_logger.addHandler(timeless_file_handler)

logger = logging.getLogger(__name__)

# 2. ------------------ ТОКЕН и запуск бота -------------------

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
if BOT_TOKEN is None:
    logger.critical("The BOT_TOKEN is not set")
    raise RuntimeError("The BOT_TOKEN is not found")

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()


async def periodic_update(db: aiosqlite.Connection, interval: int) -> None:
    while True:
        await auto_update_db(db=db)
        await asyncio.sleep(interval)


async def main():
    dp.include_routers(
        password_сhecking_router,
        personal_subject_router,
        class_subject_router,
        common_router,
        admin_router,
        profile_router,
        marks_router,
        works_router,
        fallbacks_router,
    )

    DB_DIR = Path(__file__).resolve().parent.parent / "data" / "database.db"
    async with aiosqlite.connect(DB_DIR) as db:
        await db.execute("PRAGMA foreign_keys = ON")
        db.row_factory = aiosqlite.Row
        await init_db(db=db)
        asyncio.create_task(periodic_update(db=db, interval=120))

        dp.message.outer_middleware(UserSessionOuterMiddleware(db))
        dp.callback_query.outer_middleware(UserSessionOuterMiddleware(db))

        dp.message.middleware(AuthMiddleware())
        dp.callback_query.middleware(AuthMiddleware())

        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
