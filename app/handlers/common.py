from aiogram import F, Router
from aiogram.enums import ButtonStyle
from aiogram.filters import Command, StateFilter
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from app.keyboards.common_kbs import main_menu

router = Router()


@router.message(Command("start", "home"), StateFilter(None))
@router.callback_query(F.data == "home", StateFilter(None))
async def cmd_start(event: Message | CallbackQuery):
    text = (
        "<b>Главное меню</b>\n\n"
        "Привет, в этом боте ты можешь отслеживать свои оценки и сравнивать их с оценками других\n\n"
        "Помимо обычного просмотра оценок тут есть и другие интересные и полезные фичи, "
        "которые ты обязательно должен попробовать\n\n"
        "Прямо сейчас ты уже можешь посмотреть сегодняшние оценки или увидеть рейтинг среднего балла "
        "класса по любому предмету\n\nВыбери, что ты хочешь узнать в меню ниже\n\nДля вызова справки /help"
    )

    if isinstance(event, Message):
        await event.answer(text, reply_markup=main_menu())
    else:
        await event.message.edit_text(text, reply_markup=main_menu())
        await event.answer()


@router.message(Command("help"), StateFilter(None))
async def cmd_help(message: Message):
    text = """Инструкции по использованию бота
/start, /home - Начальное меню
/help - Вызвать данную справку
/cancel - Отменить форму

/profile - Профиль
/anon - Включить анонимность
/deanon - Выключить анонимность


/marks - Меню оценок

/my_marks - Меню моих оценок
/my_subject - Мои оценки по предмету
/my_final - Мои четвертные оценки

/class_marks - Меню моих оценок
/class_subject - Мои оценки по предмету
/class_final - Мои четвертные оценки


/works - Меню работ

/my_works - Меню моих работ
/class works - Меню работ класса
/today - Мои сегодняшние работы
/controls - Кр/ср класса


/comment - Оставить отзыв
Связаться со мной — @Xaash_dusty
"""
    await message.answer(text)


@router.message(Command("test"), StateFilter(None))
async def test(m: Message):
    text = (
        "<b>🔴 Главный заголовок (Жирный)</b>\n"
        "<i>Привет! Это демонстрация всех HTML-возможностей.</i>\n\n"
        "📌 <b>Стили текста:</b>\n"
        "• Можно сделать <u>подчеркнутым</u>\n"
        "• Или даже <s>зачеркнутым словом</s>\n"
        "• А важную тайну спрятать в <tg-spoiler>вот такой спойлер</tg-spoiler>\n\n"
        "💻 <b>Код (кликни для копирования):</b>\n"
        "Ваш токен: <code>777555:secret</code>\n"
        "<pre><code class='language-python'>\n"
        "print('Это многострочный код на Python')\n"
        "</code></pre>\n"
        "💬 <b>Цитаты:</b>\n"
        "<blockquote>Обычная статичная цитата</blockquote>\n"
        "<blockquote expandable>Много текста, который по умолчанию свернут в компактный блок для удобства чтения</blockquote>\n\n"
        "🔗 <b>Навигация:</b>\n"
        "Посети мой <a href='https://github.com/Xaash-dusty/GradeBot'>Официальный сайт</a>."
    )
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📚 Оценки", callback_data="marks", style=ButtonStyle.PRIMARY
                )
            ],
            [
                InlineKeyboardButton(
                    text="✅ Сохранить", callback_data="save", style=ButtonStyle.SUCCESS
                ),
                InlineKeyboardButton(
                    text="🗑 Удалить", callback_data="delete", style=ButtonStyle.DANGER
                ),
            ],
        ]
    )
    await m.answer(text, reply_markup=keyboard)
