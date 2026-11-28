import asyncio
import logging

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError
from aiogram.types import InlineKeyboardMarkup

from app.config import ADMIN_ID
from app.database.school.catalog import MarkNotification
from app.keyboards.notifications import change_mark_kb

logger = logging.getLogger(__name__)


def _format_date(raw_date: str | None) -> str:
    if not raw_date:
        return "не указана"
    return raw_date.split("T")[0]


def _format_work_type(topic: str | None) -> str:
    if topic is None or not topic.strip() or topic.strip() == ".":
        return "отсутствует"
    words: list[str] = topic.strip().split()
    more = "..." if len(words) > 20 else ""
    return " ".join(words[:20]) + more


async def _send_safe(
    bot: Bot, chat_id: int, text: str, markup: InlineKeyboardMarkup | None = None
) -> None:
    try:
        await asyncio.sleep(0.05)
        await bot.send_message(chat_id=chat_id, text=text, reply_markup=markup)
    except TelegramForbiddenError:
        logger.info(f"Пользователь {chat_id} заблокировал бота")
    except TelegramAPIError as e:
        logger.error(f"Ошибка отправки сообщения пользователю {chat_id}: {e}")


async def notify_admin(bot: Bot, text: str) -> None:
    text = "<b>‼ Уведомление от бота ‼</b>\n\n" + text
    await _send_safe(bot=bot, chat_id=ADMIN_ID, text=text)


async def deleted_mark_notify(bot: Bot | None, mark: MarkNotification) -> None:
    if bot is None:
        return

    weight_str = (
        " за с/р" if mark.weight == 2 else " за к/р" if mark.weight == 3 else ""
    )

    text = (
        f"🗑 <b>Оценка убрана</b>\n\n"
        f"Тебе убрали оценку <b>{mark.value}</b> по предмету <b>{mark.subject}</b>{weight_str}\n"
        f"📋 Тип работы: {_format_work_type(mark.work_type)}\n"
        f"📅 Дата: {_format_date(mark.lesson_date)}"
    )

    await _send_safe(
        bot=bot,
        chat_id=mark.telegram_id,
        text=text,
        markup=change_mark_kb(mark.subject, mark.subject_id),
    )


async def new_mark_notify(bot: Bot | None, mark: MarkNotification) -> None:
    if bot is None:
        return

    weight_str = (
        " за с/р" if mark.weight == 2 else " за к/р" if mark.weight == 3 else ""
    )

    if mark.old_value is not None and mark.old_value != mark.value:
        header = "✏️ <b>Оценка изменена</b>"
        message_line = f"Тебе исправили оценку{weight_str} <s>{mark.old_value}</s> → <b>{mark.value}</b> по предмету <b>{mark.subject}</b>"
    else:
        header = "🆕 <b>Новая оценка</b>"
        message_line = f"Тебе поставили новую оценку{weight_str} <b>{mark.value}</b> по предмету <b>{mark.subject}</b>"

    text = (
        f"{header}\n\n{message_line}\n"
        f"📋 Тип работы: {_format_work_type(mark.work_type)}\n"
        f"📅 Дата: {_format_date(mark.lesson_date)}"
    )

    await _send_safe(
        bot=bot,
        chat_id=mark.telegram_id,
        text=text,
        markup=change_mark_kb(mark.subject, mark.subject_id),
    )
