from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from app.keyboards.general import main_menu
from app.middlewares.smart_reply import ReplyFunc

router = Router()


@router.message(Command("start", "home"))
@router.callback_query(F.data == "home")
async def cmd_start(event: Message | CallbackQuery, reply: ReplyFunc):
    text = (
        "<b>Главное меню</b>\n\n"
        f"Привет, {event.from_user.first_name}! 👋\n"
        "Это бот нашего класса. Здесь можно посмотреть свои оценки, средние баллы по предметам и "
        "статистику класса, а также сравнивать оценки и результаты работ с другими учениками.\n\n"
        "Выбирай нужный раздел в меню ниже. Если не знаешь, с чего начать, "
        "открой «Помощь» или напиши /help — там объяснено, что умеет бот.\n"
        "Удачи! 📚"
    )

    await reply(text=text, markup=main_menu())


@router.message(Command("help"))
async def cmd_help(message: Message, reply: ReplyFunc):
    text = (
        "<b>Справка</b>\n\n"
        "📚 <b>Оценки</b>\n"
        "/marks — меню оценок\n"
        "/my_marks — все твои оценки\n"
        "/my_subject — оценки по предмету\n"
        "/my_final — средние и итоговые оценки\n"
        "_______________\n"
        "/class_marks — меню оценок класса\n"
        "/class_subject — оценки класса по предмету\n"
        "/class_final — сравнение четвертных оценок с классом\n\n"
        "📝 <b>Работы</b>\n"
        "/works — меню работ\n"
        "/homework - домашнее задание\n"
        "/my_works — меню твоих работ\n"
        "/class_works — работы класса\n\n"
        "📘 <b>Предметы</b>\n"
        "/subjects — меню предметов\n"
        "/subj — выбрать предмет\n\n"
        "👤 <b>Профиль</b>\n"
        "/profile — твой профиль\n"
        "/anon — включить анонимность\n"
        "/deanon — выключить анонимность\n\n"
        "💬 <b>Отзывы</b>\n"
        "/comment — меню отзывов\n\n"
        "⚙️ <b>Общие команды</b>\n"
        "/start, /home — главное меню\n"
        "/help — эта справка\n"
        "/cancel — отменить текущее действие\n\n"
        "Если у тебя есть пожелания, остались вопросы или возникли проблемы — "
        "Напиши мне @Xaash_dusty или оставь отзыв"
    )
    await reply(text)
