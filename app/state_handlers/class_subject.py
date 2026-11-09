from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove
from aiosqlite import Connection, Row

from app.database.get_school_data import (
    get_class_subject_marks,
    get_subjects,
    is_subject_exists,
)
from app.keyboards.marks_kbs import class_marks_menu
from app.keyboards.subjects_kbs import class_subject_kb, subjects_reply_kb

router = Router()


class ClassSubjectState(StatesGroup):
    waiting_for_subject = State()


@router.message(Command("cancel"), StateFilter(ClassSubjectState))
async def cmd_cancel(message: Message, state: FSMContext):
    await message.answer("Выбор предмета отменен", reply_markup=ReplyKeyboardRemove())
    await message.answer(
        "Выбери, что еще ты хотел бы узнать", reply_markup=class_marks_menu()
    )
    await state.clear()


@router.message(Command("class_subject"), StateFilter(None))
@router.callback_query(F.data == "class_subject", StateFilter(None))
async def cmd_class_subject(
    event: Message | CallbackQuery, db: Connection, state: FSMContext
):
    subjects = await get_subjects(db=db)

    text = (
        "<b>Оценки класса по предмету</b>\n\n"
        "Напиши название предмета, оценки которого ты хочешь получить или воспользуйся клавиатурой\n\nДля отмены /cancel"
    )
    if isinstance(event, Message):
        await event.answer(text, reply_markup=subjects_reply_kb(subjects))
    else:
        await event.answer()
        await event.message.answer(text, reply_markup=subjects_reply_kb(subjects))

    await state.set_state(ClassSubjectState.waiting_for_subject)


@router.message(ClassSubjectState.waiting_for_subject, F.text, ~F.text.startswith("/"))
@router.callback_query(F.data.startswith("class_subject:"), StateFilter(None))
async def on_subject(event: Message | CallbackQuery, state: FSMContext, db: Connection):
    subject: str = (
        event.text if isinstance(event, Message) else event.data.split(":")[1]
    ).capitalize()
    if not await is_subject_exists(db=db, subject=subject):
        await event.answer(
            "Такого предмета нет. Выбери корректный предмет, используя клавиатуру, или отмени выбор/cancel"
        )
        return

    rows: list[Row] = await get_class_subject_marks(db=db, subject=subject)
    if not rows:
        await event.answer(
            f"<b>Оценки класса. {subject}</b>\n\n"
            "Оценок по этому предмету в классе не нашлось. Попробуй посмотреть оценки по другому предмету /class_subject"
        )
        return

    max_name_len: int = max(len(row["name"]) for row in rows)
    lines: list[str] = [f"{'Ученик':<{max_name_len}} | {'Оценки':<25} | Взвеш"]

    for r in rows:
        lines.append(
            f"{r['name']:<{max_name_len}} | {r['marks']:<25} | {r['wa_score']:.2f}"
        )

    marks_text = f"<b>Оценки класса. {subject}</b>\n\n<pre>{'\n'.join(lines)}</pre>"

    # Позже исправлю проблему отображения учеников без оценок
    best_student = max(rows, key=lambda x: x["wa_score"])["name"]
    worst_student = min(rows, key=lambda x: x["wa_score"])["name"]

    if len(rows) == 1:
        intro = (
            f"<b>Оценки класса. {subject}</b>\n\n"
            f"К сожалению, сейчас из зарегистрированных пользователей всего у 1-го есть оценки по предмету {subject}, "
            "Поэтому нет лучшего и худшего учеников\n\n"
            "Если тебе нравится пользоваться ботом, буду рад увидеть твой отзыв /comment (пока нерабочая)"
        )
    else:
        intro = (
            f"<b>Оценки класса. {subject}</b>\n\n"
            f"На данный момент, учеником/ученицей с самым высоким средним баллом в классе является {best_student}, "
            f"с самым низким — {worst_student}\n\n"
            "Если тебе нравится пользоваться ботом, буду рад увидеть твой отзыв /comment (пока нерабочая)"
        )
    if isinstance(event, Message):
        await event.answer(intro, reply_markup=ReplyKeyboardRemove())
        await event.answer(marks_text, reply_markup=class_subject_kb(subject))
    else:
        await event.answer()
        await event.message.answer(intro, reply_markup=ReplyKeyboardRemove())
        await event.message.answer(marks_text, reply_markup=class_subject_kb(subject))
    await state.clear()


@router.message(ClassSubjectState.waiting_for_subject)
async def on_invalid_subject(message: Message):
    if message.text is not None and message.text.startswith("/"):
        await message.answer(
            "В данный момент комнады недоступны. Чтобы прекратить выбор предмета напиши /cancel"
        )
        return
    await message.answer(
        "Ты должен ввести имя предмета. Воспользуйся клавиатурой или отмени /cancel"
    )
