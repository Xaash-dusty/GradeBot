import logging
from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove
from aiosqlite import Connection, Row

from database.get_school_data import (
    get_subject_id,
    get_subjects,
    get_user_subject_marks,
)
from keyboards.personal_marks_kbs import (
    personal_menu,
    personal_subjects_reply_kb,
    under_personal_subject_kb,
)

router = Router()
logger = logging.getLogger(__name__)


class SubjectState(StatesGroup):
    waiting_for_subject = State()


@router.message(Command("cancel"), StateFilter(SubjectState))
async def cancel_form(message: Message, state: FSMContext):
    await message.answer(
        "Выбор предмета <b>отменен</b>", reply_markup=ReplyKeyboardRemove()
    )
    await message.answer(
        "Выбери, что еще ты хотел бы узнать", reply_markup=personal_menu()
    )
    await state.clear()


@router.message(Command("my_subject"), StateFilter(None))
@router.callback_query(F.data == "personal_subject", StateFilter(None))
async def cmd_my_marks_subject(
    event: Message | CallbackQuery, db: Connection, state: FSMContext, status: str
):
    is_message = isinstance(event, Message)
    if status != "active":
        await event.answer("Твой аккаунт не активирован. Для активации /activate")
        return

    subjects = await get_subjects(db=db)
    if is_message:
        await event.answer(
            "Напиши название предмета, оценки которого ты хочешь получить или воспользуйся клавиатурой\n\nДля отмены /cancel",
            reply_markup=personal_subjects_reply_kb(subjects),
        )
    else:
        await event.message.delete()
        await event.message.answer(
            "Напиши название предмета, оценки которого ты хочешь получить или воспользуйся клавиатурой\n\nДля отмены /cancel",
            reply_markup=personal_subjects_reply_kb(subjects),
        )
        await event.answer()

    await state.set_state(SubjectState.waiting_for_subject)


@router.message(SubjectState.waiting_for_subject, F.text, ~F.text.startswith("/"))
async def on_subject(message: Message, state: FSMContext, db: Connection, status: str):
    if status != "active":
        await message.answer("Твой аккаунт не активирован. Для активации /activate")
        return

    subject_id: int | None = await get_subject_id(db=db, subject=message.text)
    if subject_id is None:
        await message.answer(
            "Такого предмета нет. Выбери корректный предмет, используя клавиатуру, или отмени /cancel"
        )
        return

    await state.clear()

    rows: list[Row] = await get_user_subject_marks(
        db=db, tg_id=message.from_user.id, subject_id=subject_id
    )
    blocks: list[str] = []
    for r in rows:
        date = datetime.fromisoformat(r["date"]).strftime("%d.%m")
        blocks.append(
            f"📊 <b>Оценка: {r['mark']}</b> (вес: {r['weight']}) | 🗓 {date}\n"
            f"└ <i>Тип:</i> {r['type']}\n"
            f"└ <i>Тема:</i> {r['title']}"
        )

    text = f"<b>{message.text.upper():^90}</b>\n\n{'\n\n'.join(blocks)}"
    await message.answer(text, reply_markup=ReplyKeyboardRemove())
    await message.answer(
        f"Ты можешь сравнить свои оценки по предмету '{message.text}' с другими учениками",
        reply_markup=under_personal_subject_kb(),
    )


@router.message(SubjectState.waiting_for_subject)
async def on_invalid_subject(message: Message):
    if message.text is not None and message.text.startswith("/"):
        await message.answer(
            "В данный момент комнады недоступны. Чтобы прекратить выбор предмета напиши /cancel"
        )
        return
    await message.answer(
        "Ты должен ввести имя предмета. Воспользуйся клавиатурой или отмени /cancel"
    )
