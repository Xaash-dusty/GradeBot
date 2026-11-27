from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiosqlite import Connection

from app.callbacks.subject import SubjectInfoCb
from app.database.school.catalog import get_canonical_subject_name
from app.keyboards.subjects import subject_info_kb, subjects_menu
from app.middlewares.smart_reply import ReplyFunc
from app.states.subject import SubjectInfoState
from app.utils.subjects import ask_subject

router = Router()


@router.message(Command("subjects"))
@router.callback_query(F.data == "subjects_menu")
async def send_subjects_menu(
    event: Message | CallbackQuery,
    reply: ReplyFunc,
    callback_data: SubjectInfoCb | None = None,
):
    await reply("Блок предметов", markup=subjects_menu())


@router.message(Command("subj"), StateFilter(None))
@router.callback_query(SubjectInfoCb.filter(~F.subject), StateFilter(None))
async def set_waiting_for_subject(
    event: Message | CallbackQuery,
    state: FSMContext,
    reply: ReplyFunc,
    db: Connection,
    callback_data: SubjectInfoCb | None = None,
):
    await ask_subject(
        reply=reply,
        db=db,
        state=state,
        title="Информация о предмете",
        target_state=SubjectInfoState.waiting_for_subject,
    )


@router.message(Command("cancel"), StateFilter(SubjectInfoState))
async def cmd_cancel(message: Message, reply: ReplyFunc):
    await reply("Что еще хочешь узнать?", markup=subjects_menu())


@router.message(SubjectInfoState.waiting_for_subject, F.text, ~F.text.startswith("/"))
async def on_subject_msg(message: Message, db: Connection, reply: ReplyFunc):
    subject: str | None = await get_canonical_subject_name(db=db, subject=message.text)
    if not subject:
        await message.answer(
            "Не нашёл такой предмет. Проверь название или выбери предмет кнопкой ниже."
        )
        return

    # rows: list[Row] = await ...
    await reply(
        f"Здесь будет инфо о предмете {subject}", markup=subject_info_kb(subject)
    )
