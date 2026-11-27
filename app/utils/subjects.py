from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State
from aiosqlite import Connection, Row

from app.database.school.catalog import get_subjects
from app.keyboards.subjects import subjects_reply_kb
from app.middlewares.smart_reply import ReplyFunc


async def ask_subject(
    reply: ReplyFunc,
    db: Connection,
    state: FSMContext,
    title: str,
    target_state: State,
):
    subjects: list[Row] | None = await get_subjects(db=db)
    if not subjects:
        await reply("Не удалось найти предметы")
        return

    text = (
        f"<b>{title}</b>\n\n"
        "Выбери предмет кнопкой ниже или напиши его название.\n\n"
        "/cancel — отменить выбор"
    )
    await reply(text=text, markup=subjects_reply_kb(subjects), do_edit=False)
    await state.set_state(target_state)
