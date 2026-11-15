from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove
from aiosqlite import Connection, Row

from app.database.school.catalog import get_subjects, subject_exists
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


@router.message(
    PersonalSubjectState.waiting_for_subject, F.text, ~F.text.startswith("/")
)
@router.callback_query(F.data.startswith("personal_subject:"), StateFilter(None))
async def on_personal_subject(
    event: Message | CallbackQuery,
    state: FSMContext,
    db: Connection,
):
    subject: str = (
        event.text if isinstance(event, Message) else event.data.split(":")[1]
    ).capitalize()

    if not await subject_exists(db=db, subject=subject):
        await event.answer(
            "Не нашёл такой предмет. Проверь название или выбери предмет кнопкой ниже."
        )
        return

    rows: list[Row] = await get_user_subject_marks(
        db=db,
        tg_id=event.from_user.id,
        subject=subject,
    )

    if not rows:
        text = f"<b>Твои оценки. {subject}</b>\n\nПока нет оценок по этому предмету."

        if isinstance(event, Message):
            await event.answer("Выбор завершён.", reply_markup=ReplyKeyboardRemove())
            await event.answer(text, reply_markup=personal_subject_kb(subject))
        else:
            await event.answer()
            await event.message.answer(text, reply_markup=personal_subject_kb(subject))

        await state.clear()
        return

    marks: list[int] = [int(row["mark"]) for row in rows]
    weights: list[float] = [float(row["weight"]) for row in rows]

    average: float = sum(marks) / len(marks)
    weight_sum: float = sum(weights)

    weighted_average: float = (
        sum(mark * weight for mark, weight in zip(marks, weights)) / weight_sum
    )

    blocks: list[str] = [
        f"📚 <b>Твои оценки. {subject}</b>",
        (
            f"Всего оценок: <b>{len(marks)}</b>\n"
            f"Средний балл: <code>{average:.2f}</code>\n"
            f"С учётом веса: <code>{weighted_average:.2f}</code>"
        ),
    ]

    for r in rows:
        date: str = datetime.fromisoformat(r["date"]).strftime("%d.%m")
        weight = float(r["weight"])

        blocks.append(
            f"<b>{r['mark']}</b> — 🗓 {date} — вес ×{weight:g}\n"
            f"└ {r['type']} · {r['title']}"
        )

    text = "\n\n".join(blocks)

    if isinstance(event, Message):
        await event.answer("Выбор завершён.", reply_markup=ReplyKeyboardRemove())
        await event.answer(text, reply_markup=personal_subject_kb(subject))
    else:
        await event.answer()
        await event.message.answer(text, reply_markup=personal_subject_kb(subject))

    await state.clear()


@router.message(ClassSubjectState.waiting_for_subject, F.text, ~F.text.startswith("/"))
@router.callback_query(F.data.startswith("class_subject:"), StateFilter(None))
async def on_class_subject(
    event: Message | CallbackQuery,
    state: FSMContext,
    db: Connection,
):
    subject: str = (
        event.text if isinstance(event, Message) else event.data.split(":")[1]
    ).capitalize()

    if not await subject_exists(db=db, subject=subject):
        await event.answer(
            "Не нашёл такой предмет. Проверь название или выбери предмет кнопкой ниже."
        )
        return

    rows: list[Row] = await get_class_subject_marks(db=db, subject=subject)

    if not rows:
        text = f"<b>Оценки класса. {subject}</b>\n\nПока нет оценок по этому предмету."

        if isinstance(event, Message):
            await event.answer("Выбор завершён.", reply_markup=ReplyKeyboardRemove())
            await event.answer(text, reply_markup=class_subject_kb(subject))
        else:
            await event.answer()
            await event.message.answer(text, reply_markup=class_subject_kb(subject))

        await state.clear()
        return

    blocks: list[str] = [
        f"📚 <b>Оценки класса. {subject}</b>",
        (
            f"Учеников с оценками: <b>{len(rows)}</b>\n"
            "Средний балл указан с учётом веса работ."
        ),
    ]

    for r in rows:
        blocks.append(
            f"<b>{r['name']}</b> — <code>{r['wa_score']:.2f}</code>\n"
            f"Оценки: {r['marks']}"
        )

    best_student: Row = max(rows, key=lambda x: x["wa_score"])
    worst_student: Row = min(rows, key=lambda x: x["wa_score"])

    if len(rows) != 1 and best_student["wa_score"] != worst_student["wa_score"]:
        blocks.append(
            f"✔ Лучшим учеником является {best_student['name']} с баллом {best_student['wa_score']}. Поздравляем ✨!\n"
            f"❌ А худшим — {worst_student['name']} с баллом {worst_student['wa_score']}. Оскорбляем 🤢!"
        )

    blocks.append("<i>Показаны ученики, чьи аккаунты подключены к боту.</i>")

    text: str = "\n\n".join(blocks)

    if isinstance(event, Message):
        await event.answer("Выбор завершён.", reply_markup=ReplyKeyboardRemove())
        await event.answer(text, reply_markup=class_subject_kb(subject))
    else:
        await event.answer()
        await event.message.answer(text, reply_markup=class_subject_kb(subject))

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
