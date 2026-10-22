from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove
from aiosqlite import Connection, Row

from database.get_school_data import (
    get_class_subject_marks,
    get_subjects,
)
from keyboards.class_marks_kbs import class_menu, class_subject_kb
from keyboards.common_menus import subjects_reply_kb

router = Router()


class ClassSubjectState(StatesGroup):
    waiting_for_subject = State()


@router.message(Command("cancel"), StateFilter(ClassSubjectState))
async def cmd_cancel(message: Message, state: FSMContext):
    await message.answer("Выбор предмета отменен", reply_markup=ReplyKeyboardRemove())
    await message.answer(
        "Выбери, что еще ты хотел бы узнать", reply_markup=class_menu()
    )
    await state.clear()


@router.message(Command("class_subject"), StateFilter(None))
@router.callback_query(F.data == "class_subject", StateFilter(None))
async def cmd_class_subject(
    event: Message | CallbackQuery, db: Connection, state: FSMContext
):
    subjects = await get_subjects(db=db)
    text = "Напиши название предмета, оценки которого ты хочешь получить или воспользуйся клавиатурой\n\nДля отмены /cancel"
    if isinstance(event, Message):
        await event.answer(text, reply_markup=subjects_reply_kb(subjects))
    else:
        await event.message.delete()
        await event.message.answer(text, reply_markup=subjects_reply_kb(subjects))
        await event.answer()

    await state.set_state(ClassSubjectState.waiting_for_subject)


@router.message(ClassSubjectState.waiting_for_subject, F.text, ~F.text.startswith("/"))
@router.callback_query(F.data.startswith("class_subject:"), StateFilter(None))
async def on_subject(event: Message | CallbackQuery, state: FSMContext, db: Connection):
    subject: str = event.text if isinstance(event, Message) else event.data.split(":")[1]
    rows: list[Row] = await get_class_subject_marks(db=db, subject=subject)

    if not rows:
        await event.answer(
            "Такого предмета нет. Выбери корректный предмет, используя клавиатуру, или отмени /cancel"
        )
        return

    max_name_len: int = max(len(row["name"]) for row in rows)
    lines: list[str] = [f"{'Ученик':<{max_name_len}} | {'Оценки':<25} | Ср.вз"]

    for r in rows:
        lines.append(
            f"{r['name']:<{max_name_len}} | {r['marks']:<25} | {r['wa_score']:.2f}"
        )

    text = f"<b>Оценки класса. {subject}</b>\n\n<pre>{'\n'.join(lines)}</pre>"
    # Меню класса, мои оценки по "предмет", домой
    if isinstance(event, Message):
        await event.answer(text, reply_markup=class_subject_kb(subject))
        msg: Message = await event.answer("...", reply_markup=ReplyKeyboardRemove())
        await msg.delete()
    else:
        await event.message.edit_text(text, reply_markup=class_subject_kb(subject))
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
