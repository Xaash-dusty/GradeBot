import asyncio
import logging

import aiosqlite
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.admin_notifier import notify_admin
from app.config import BOT_TOKEN, DB_DIR, setup_logging

setup_logging()
logger = logging.getLogger(__name__)

if BOT_TOKEN is None:
    logger.critical("The BOT_TOKEN is not set")
    raise RuntimeError("The BOT_TOKEN is not found")

from app.database.initialization import init_db
from app.handlers.admin_control import router as admin_router
from app.handlers.common import router as common_router
from app.handlers.fallbacks import router as fallbacks_router
from app.handlers.marks import router as marks_router
from app.handlers.moder_control import router as moder_router
from app.handlers.profile import router as profile_router
from app.handlers.works import router as works_router
from app.middlewares.auth_mw import AuthMiddleware
from app.middlewares.user_outer_mw import UserSessionOuterMiddleware
from app.state_handlers.check_password import router as password_сhecking_router
from app.state_handlers.class_subject import router as class_subject_router
from app.state_handlers.leave_comment import router as comment_router
from app.state_handlers.personal_subject import router as personal_subject_router
from app.updater import auto_update_db

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()


async def periodic_update(db: aiosqlite.Connection, interval: int) -> None:
    while True:
        await auto_update_db(db=db)
        await asyncio.sleep(interval)


async def main():
    dp.include_routers(
        password_сhecking_router,
        comment_router,
        personal_subject_router,
        class_subject_router,
        common_router,
        admin_router,
        moder_router,
        profile_router,
        marks_router,
        works_router,
        fallbacks_router,
    )

    async with aiosqlite.connect(DB_DIR) as db:
        await db.execute("PRAGMA foreign_keys = ON")
        db.row_factory = aiosqlite.Row
        await init_db(db=db)
        asyncio.create_task(periodic_update(db=db, interval=120))

        dp.message.outer_middleware(UserSessionOuterMiddleware(db))
        dp.callback_query.outer_middleware(UserSessionOuterMiddleware(db))

        dp.message.middleware(AuthMiddleware())
        dp.callback_query.middleware(AuthMiddleware())

        await notify_admin(bot=bot, text="Бот запущен")

        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
