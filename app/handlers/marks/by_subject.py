from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove
from aiosqlite import Connection, Row

from app.database.school.catalog import get_subjects, is_subject_exists
from app.database.school.marks import get_class_subject_marks, get_user_subject_marks
from app.keyboards.marks import class_marks_menu
from app.keyboards.subjects import (
    class_subject_kb,
    personal_subject_kb,
    subjects_reply_kb,
)
from app.states.marks import ClassSubjectState, PersonalSubjectState
from app.utils.text_interface import pluralize

router = Router()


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


@router.message(Command("cancel"), StateFilter(ClassSubjectState, PersonalSubjectState))
async def cmd_cancel(message: Message, state: FSMContext):
    await message.answer("Выбор предмета отменен", reply_markup=ReplyKeyboardRemove())
    await message.answer(
        "Выбери, что еще ты хотел бы узнать", reply_markup=class_marks_menu()
    )
    await state.clear()


@router.message(
    PersonalSubjectState.waiting_for_subject, F.text, ~F.text.startswith("/")
)
@router.callback_query(F.data.startswith("personal_subject:"), StateFilter(None))
async def on_personal_subject(
    event: Message | CallbackQuery, state: FSMContext, db: Connection
):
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
            reply_markup=personal_subject_kb(subject),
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


@router.message(ClassSubjectState.waiting_for_subject, F.text, ~F.text.startswith("/"))
@router.callback_query(F.data.startswith("class_subject:"), StateFilter(None))
async def on_class_subject(
    event: Message | CallbackQuery, state: FSMContext, db: Connection
):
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
            f"К сожалению, сейчас из зарегистрированных пользователей всего у одного есть оценки по предмету {subject}. "
            "Поэтому нет лучшего и худшего учеников\n\n"
            "Если тебе нравится пользоваться ботом, буду рад увидеть твой отзыв /comment"
        )
    else:
        intro = (
            f"<b>Оценки класса. {subject}</b>\n\n"
            f"На данный момент, учеником/ученицей с самым высоким средним баллом в классе является {best_student}, "
            f"с самым низким — {worst_student}\n\n"
            "Если тебе нравится пользоваться ботом, буду рад увидеть твой отзыв /comment"
        )
    if isinstance(event, Message):
        await event.answer(intro, reply_markup=ReplyKeyboardRemove())
        await event.answer(marks_text, reply_markup=class_subject_kb(subject))
    else:
        await event.answer()
        await event.message.answer(intro, reply_markup=ReplyKeyboardRemove())
        await event.message.answer(marks_text, reply_markup=class_subject_kb(subject))
    await state.clear()


@router.message(
    ClassSubjectState.waiting_for_subject, PersonalSubjectState.waiting_for_subject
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
