import asyncio
import logging

import aiosqlite
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.config import BOT_TOKEN, DB_DIR
from app.logging_config import setup_logging
from app.notifications import notify_admin

setup_logging()
logger = logging.getLogger(__name__)

if BOT_TOKEN is None:
    logger.critical("The BOT_TOKEN is not set")
    raise RuntimeError("The BOT_TOKEN is not found")

from app.database.initialization import init_db
from app.handlers import router
from app.middlewares.account import AccountParametersMiddleware
from app.middlewares.auth import AuthMiddleware
from app.middlewares.msg_logging import MessageLoggingMiddleware
from app.middlewares.smart_reply import SmartReplyMiddleware
from app.middlewares.user import UserCheckMiddleware
from app.services.migration import run_migrations
from app.services.school_sync import periodic_update

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()


@dp.startup()
async def on_startup(bot: Bot):
    await notify_admin(bot=bot, text="🟢 Бот запущен!")


@dp.shutdown()
async def on_shutdown(bot: Bot):
    await notify_admin(bot=bot, text="🔴 Бот остановлен!")


async def main():
    dp.include_router(router)

    async with aiosqlite.connect(DB_DIR) as db:
        await db.execute("PRAGMA foreign_keys = ON")
        await db.create_function("PY_LOWER", 1, lambda s: s.lower() if s else None)
        db.row_factory = aiosqlite.Row

        await init_db(db=db)
        await run_migrations(db=db)
        asyncio.create_task(periodic_update(db=db, bot=bot, interval=120))

        dp.message.outer_middleware(UserCheckMiddleware(db))
        dp.callback_query.outer_middleware(UserCheckMiddleware(db))

        dp.message.outer_middleware(AccountParametersMiddleware())
        dp.callback_query.outer_middleware(AccountParametersMiddleware())

        dp.message.outer_middleware(MessageLoggingMiddleware())
        dp.callback_query.outer_middleware(MessageLoggingMiddleware())

        dp.message.middleware(SmartReplyMiddleware())
        dp.callback_query.middleware(SmartReplyMiddleware())

        dp.message.middleware(AuthMiddleware())
        dp.callback_query.middleware(AuthMiddleware())

        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
