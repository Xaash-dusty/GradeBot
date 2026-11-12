import logging

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from app.config import ADMIN_ID

logger = logging.getLogger(__name__)


async def notify_admin(bot: Bot, text: str) -> None:
    text = "<b>‼ Уведомление от бота ‼</b>\n\n" + text

    try:
        await bot.send_message(chat_id=ADMIN_ID, text=text)
    except TelegramAPIError as e:
        logger.error(f"Не удалось отправить сообщение админу {ADMIN_ID}: {e}")
