from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove
from aiosqlite import Connection, Row

from app.database.school.catalog import (
    get_canonical_subject_name,
    get_subjects,
)
from app.database.school.marks import get_class_subject_marks, get_user_subject_marks
from app.keyboards.marks import (
    class_marks_menu,
    personal_marks_menu,
)
from app.keyboards.subjects import (
    class_subject_kb,
    personal_subject_kb,
    subjects_reply_kb,
)
from app.states.marks import ClassSubjectState, PersonalSubjectState
from app.texts.subjects import format_class_subject_info, format_personal_subject_info

router = Router()


@router.message(Command("my_subject"), StateFilter(None))
@router.callback_query(F.data == "personal_subject", StateFilter(None))
async def cmd_personal_subject(
    event: Message | CallbackQuery, db: Connection, state: FSMContext
):
    subjects = await get_subjects(db=db)

    text = (
        "<b>Твои оценки по предмету</b>\n\n"
        "Выбери предмет кнопкой ниже или напиши его название.\n\n"
        "/cancel — отменить выбор"
    )
    if isinstance(event, Message):
        await event.answer(text, reply_markup=subjects_reply_kb(subjects))
    else:
        await event.answer()
        await event.message.answer(text, reply_markup=subjects_reply_kb(subjects))

    await state.set_state(PersonalSubjectState.waiting_for_subject)


@router.message(Command("class_subject"), StateFilter(None))
@router.callback_query(F.data == "class_subject", StateFilter(None))
async def cmd_class_subject(
    event: Message | CallbackQuery, db: Connection, state: FSMContext
):
    subjects = await get_subjects(db=db)

    text = (
        "<b>Оценки класса по предмету</b>\n\n"
        "Выбери предмет кнопкой ниже или напиши его название.\n\n"
        "/cancel — отменить выбор"
    )
    if isinstance(event, Message):
        await event.answer(text, reply_markup=subjects_reply_kb(subjects))
    else:
        await event.answer()
        await event.message.answer(text, reply_markup=subjects_reply_kb(subjects))

    await state.set_state(ClassSubjectState.waiting_for_subject)


@router.message(Command("cancel"), StateFilter(ClassSubjectState, PersonalSubjectState))
async def cmd_cancel(message: Message, state: FSMContext):
    current_state = await state.get_state()
    await state.clear()
    await message.answer(
        "Выбор предмета отменён.",
        reply_markup=ReplyKeyboardRemove(),
    )

    if current_state == PersonalSubjectState.waiting_for_subject:
        await message.answer(
            "Выбери, куда перейти дальше.", reply_markup=personal_marks_menu()
        )
    else:
        await message.answer(
            "Выбери, куда перейти дальше.", reply_markup=class_marks_menu()
        )


def _extract_raw_subject(event: Message | CallbackQuery) -> str:
    """Извлекает введенное название предмета из сообщения или callback-данных."""
    if isinstance(event, Message):
        return (event.text or "").strip()
    if event.data and ":" in event.data:
        return event.data.split(":")[1].strip()
    return ""


@router.message(
    PersonalSubjectState.waiting_for_subject, F.text, ~F.text.startswith("/")
)
@router.callback_query(F.data.startswith("personal_subject:"), StateFilter(None))
async def on_personal_subject(
    event: Message | CallbackQuery,
    state: FSMContext,
    db: Connection,
):
    raw_subject: str = _extract_raw_subject(event)
    subject: str | None = await get_canonical_subject_name(db=db, subject=raw_subject)

    if not subject:
        msg_text = (
            "Не нашёл такой предмет. Проверь название или выбери предмет кнопкой ниже."
        )
        if isinstance(event, Message):
            await event.answer(msg_text)
        else:
            await event.answer(msg_text, show_alert=True)
        return

    rows: list[Row] = await get_user_subject_marks(
        db=db,
        tg_id=event.from_user.id,
        subject=subject,
    )

    text: str = format_personal_subject_info(subject=subject, rows=rows)
    keyboard = personal_subject_kb(subject)

    if isinstance(event, Message):
        await event.answer("Выбор завершён.", reply_markup=ReplyKeyboardRemove())
        await event.answer(text, reply_markup=keyboard)
    else:
        await event.answer()
        if event.message:
            await event.message.edit_text(text, reply_markup=keyboard)

    await state.clear()


@router.message(ClassSubjectState.waiting_for_subject, F.text, ~F.text.startswith("/"))
@router.callback_query(F.data.startswith("class_subject:"), StateFilter(None))
async def on_class_subject(
    event: Message | CallbackQuery,
    state: FSMContext,
    db: Connection,
):
    raw_subject: str = _extract_raw_subject(event)
    subject: str | None = await get_canonical_subject_name(db=db, subject=raw_subject)

    if not subject:
        msg_text = (
            "Не нашёл такой предмет. Проверь название или выбери предмет кнопкой ниже."
        )
        if isinstance(event, Message):
            await event.answer(msg_text)
        else:
            await event.answer(msg_text, show_alert=True)
        return

    rows: list[Row] = await get_class_subject_marks(db=db, subject=subject)

    text: str = format_class_subject_info(subject=subject, rows=rows)
    keyboard = class_subject_kb(subject)

    if isinstance(event, Message):
        await event.answer("Выбор завершён.", reply_markup=ReplyKeyboardRemove())
        await event.answer(text, reply_markup=keyboard)
    else:
        await event.answer()
        if event.message:
            await event.message.edit_text(text, reply_markup=keyboard)

    await state.clear()


@router.message(
    StateFilter(
        ClassSubjectState.waiting_for_subject, PersonalSubjectState.waiting_for_subject
    )
)
async def on_invalid_subject(message: Message):
    if message.text is not None and message.text.startswith("/"):
        await message.answer(
            "В данный момент комнады недоступны. Чтобы прекратить выбор предмета напиши /cancel"
        )
        return
    await message.answer(
        "Ты должен ввести имя предмета. Воспользуйся клавиатурой или отмени /cancel"
    )
