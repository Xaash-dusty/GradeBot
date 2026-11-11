from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove
from aiosqlite import Connection, Row

from app.database.get_school_data import (
    get_subjects,
    get_user_subject_marks,
    is_subject_exists,
)
from app.keyboards.marks_kbs import personal_marks_menu
from app.keyboards.subjects_kbs import personal_subject_kb, subjects_reply_kb
from app.text_interface import pluralize

router = Router()


class PersonalSubjectState(StatesGroup):
    waiting_for_subject = State()


@router.message(Command("cancel"), StateFilter(PersonalSubjectState))
async def cmd_cancel(message: Message, state: FSMContext):
    await message.answer("Выбор предмета отменен", reply_markup=ReplyKeyboardRemove())
    await message.answer(
        "Выбери, что еще ты хотел бы узнать", reply_markup=personal_marks_menu()
    )
    await state.clear()


@router.message(Command("my_subject"), StateFilter(None))
@router.callback_query(F.data == "personal_subject", StateFilter(None))
async def cmd_personal_subject(
    event: Message | CallbackQuery, db: Connection, state: FSMContext
):
    subjects = await get_subjects(db=db)

    text = (
        "<b>Твои оценки по предмету</b>\n\n"
        "Напиши название предмета, оценки которого ты хочешь получить или воспользуйся клавиатурой\n\nДля отмены /cancel"
    )
    if isinstance(event, Message):
        await event.answer(text, reply_markup=subjects_reply_kb(subjects))
    else:
        await event.answer()
        await event.message.answer(text, reply_markup=subjects_reply_kb(subjects))

    await state.set_state(PersonalSubjectState.waiting_for_subject)


@router.message(
    PersonalSubjectState.waiting_for_subject, F.text, ~F.text.startswith("/")
)
@router.callback_query(F.data.startswith("personal_subject:"), StateFilter(None))
async def on_subject(event: Message | CallbackQuery, state: FSMContext, db: Connection):
    subject: str = (
        event.text if isinstance(event, Message) else event.data.split(":")[1]
    ).capitalize()
    if not await is_subject_exists(db=db, subject=subject):
        await event.answer(
            "Такого предмета нет. Выбери корректный предмет, используя клавиатуру, или отмени выбор /cancel"
        )
        return

    rows: list[Row] = await get_user_subject_marks(
        db=db, tg_id=event.from_user.id, subject=subject
    )
    if not rows:
        await event.answer(
            f"<b>Твои оценки. {subject}</b>\n\n"
            "Оценок по этому предмету не нашлось. Попробуй посмотреть оценки по другому предмету",
            reply_markup=personal_subject_kb(subject)
        )
        return

    blocks: list[str] = [f"<b>Твои оценки. {subject}</b>"]

    for r in rows:
        date = datetime.fromisoformat(r["date"]).strftime("%d.%m")
        blocks.append(
            f"📊 <b>Оценка: {r['mark']}</b> (вес: {r['weight']}) | 🗓 {date}\n"
            f"└ <i>Тип:</i> {r['type']}\n"
            f"└ <i>Тема:</i> {r['title']}"
        )

    count_marks: str = pluralize(len(rows), one="оценку", two="оценки", many="оценок")
    intro = (
        f"<b>Твои оценки. {subject}</b>\n\n"
        f"Ты получил {count_marks} по предмету {subject}. "
        f"Ниже собрана информация о {'них' if len(rows) > 1 else 'ней'}\n"
        "Ты также можешь узнать о последних работах, воспользовашись командой /works\n\n"
        "Если тебе нравится пользоваться ботом, буду рад увидеть твой отзыв /comment"
    )
    if isinstance(event, Message):
        await event.answer(intro, reply_markup=ReplyKeyboardRemove())
        await event.answer(
            "\n\n".join(blocks), reply_markup=personal_subject_kb(subject)
        )
    else:
        await event.answer()
        await event.message.answer(intro, reply_markup=ReplyKeyboardRemove())
        await event.message.answer(
            "\n\n".join(blocks), reply_markup=personal_subject_kb(subject)
        )
    await state.clear()


@router.message(PersonalSubjectState.waiting_for_subject)
async def on_invalid_subject(message: Message):
    if message.text is not None and message.text.startswith("/"):
        await message.answer(
            "В данный момент комнады недоступны. Чтобы прекратить выбор предмета напиши /cancel"
        )
        return
    await message.answer(
        "Ты должен ввести имя предмета. Воспользуйся клавиатурой или отмени /cancel"
    )
