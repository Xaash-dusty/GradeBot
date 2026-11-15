from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.types import CallbackQuery, Message

from app.keyboards.common import main_menu

router = Router()


@router.message(Command("start", "home"), StateFilter(None))
@router.callback_query(F.data == "home", StateFilter(None))
async def cmd_start(event: Message | CallbackQuery):
    text = (
        "<b>Главное меню</b>\n\n"
        "Привет! Здесь ты можешь следить за своими оценками и работами, "
        "а также смотреть оценки и работы всего класса.\n\n"
        "Выбирай нужный раздел в меню ниже.\n\n"
        "Список команд и справка — /help"
    )

    if isinstance(event, Message):
        await event.answer(text, reply_markup=main_menu())
    else:
        await event.message.edit_text(text, reply_markup=main_menu())
        await event.answer()


@router.message(Command("help"), StateFilter(None))
async def cmd_help(message: Message):
    text = (
        "<b>Справка</b>\n\n"
        "📚 <b>Оценки</b>\n"
        "/marks — меню оценок\n"
        "/my_marks — все твои оценки\n"
        "/my_subject — оценки по предмету\n"
        "/my_final — средние и итоговые оценки\n"
        "/class_marks — меню оценок класса\n"
        "/class_subject — оценки класса по предмету\n"
        "/class_final — сравнение среднего балла с классом\n\n"
        "📝 <b>Работы</b>\n"
        "/works — меню работ\n"
        "/my_works — меню твоих работ\n"
        "/today — твои работы за сегодня\n"
        "/class_works — работы класса\n"
        "/controls — последние контрольные и самостоятельные класса\n\n"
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
        "Остались вопросы или возникли проблемы? "
        "Напиши мне @Xaash_dusty"
    )
    await message.answer(text)
