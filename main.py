import asyncio
import logging
import os
from pathlib import Path

import aiosqlite
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from dotenv import load_dotenv

from database.initialization import init_db
from handlers.admin_control import router as admin_router
from handlers.class_marks import router as class_marks_router
from handlers.common import router as common_router
from handlers.dnevnik_activation import router as dnevnik_activation_router
from handlers.fallbacks import router as fallbacks_router
from handlers.personal_marks import router as personal_marks_router
from handlers.profile import router as profile_router
from middlewares.add_user_mw import AddUserMiddleware
from middlewares.auth_mw import AuthMiddleware
from middlewares.user_outer_mw import UserSessionOuterMiddleware
from state_handlers.check_password import router as password_сhecking_router
from state_handlers.personal_subject import router as personal_subject_router
from updater import auto_update_db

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

session_file_handler = logging.FileHandler(
    filename="logs/sessional_logs.log", mode="w", encoding="utf-8"
)
session_file_handler.setLevel(logging.DEBUG)
session_file_handler.setFormatter(formatter)


timeless_file_handler = logging.FileHandler(
    filename="logs/timeless_logs.log", mode="a", encoding="utf-8"
)
timeless_file_handler.setLevel(logging.DEBUG)
timeless_file_handler.setFormatter(formatter)


root_logger.addHandler(console_handler)
root_logger.addHandler(session_file_handler)
root_logger.addHandler(timeless_file_handler)

logger = logging.getLogger(__name__)

# 2. ------------------ ТОКЕН и запуск бота -------------------

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
if TOKEN is None:
    logger.critical("The Token is not set")
    raise RuntimeError("The Token is not found")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()


async def periodic_update(db: aiosqlite.Connection, interval: int) -> None:
    while True:
        await auto_update_db(db=db)
        await asyncio.sleep(interval)


async def main():
    dp.include_routers(
        password_сhecking_router,
        personal_subject_router,
        common_router,
        admin_router,
        profile_router,
        dnevnik_activation_router,
        personal_marks_router,
        class_marks_router,
        fallbacks_router,
    )

    DB_DIR = Path(__file__).resolve().parent / "data" / "database.db"
    async with aiosqlite.connect(DB_DIR) as db:
        db.row_factory = aiosqlite.Row
        await init_db(db=db)
        asyncio.create_task(periodic_update(db=db, interval=120))

        dp.message.outer_middleware(UserSessionOuterMiddleware(db))
        dp.callback_query.outer_middleware(UserSessionOuterMiddleware(db))

        dp.message.middleware(AddUserMiddleware())
        dp.callback_query.middleware(AddUserMiddleware())

        dp.message.middleware(AuthMiddleware())
        dp.callback_query.middleware(AuthMiddleware())

        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
