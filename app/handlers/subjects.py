from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from aiosqlite import Connection, Row

from app.callbacks.subject import SubjectCb
from app.database.school.catalog import get_canonical_subject_row, get_subject_by_id
from app.database.school.marks import get_class_subject_marks, get_user_subject_marks
from app.database.school.subjects import (
    SubjectInfo,
    get_subject_info,
    get_subjects_leaderboard,
)
from app.keyboards.marks import class_marks_menu, personal_marks_menu
from app.keyboards.subjects import (
    subject_card_kb,
    subjects_leaderboard_kb,
    subjects_menu,
)
from app.middlewares.smart_reply import ReplyFunc
from app.states.subject import SubjectState
from app.texts.subjects.marks_design import (
    format_class_subject_marks,
    format_personal_subject_marks,
)
from app.texts.subjects.overview_design import (
    format_subject_overview,
    format_subjects_leaderboard,
)
from app.utils.subjects import ask_subject

router = Router()

_TAB_CONFIG: dict[str, tuple[str, State, str]] = {
    "info": ("Информация о предмете", SubjectState.waiting_for_info, "subjects"),
    "my": ("Твои оценки по предмету", SubjectState.waiting_for_personal, "my_marks"),
    "class": (
        "Оценки класса по предмету",
        SubjectState.waiting_for_class,
        "class_marks",
    ),
}

_STATE_TO_CONTEXT: dict[str, tuple[str, str]] = {
    SubjectState.waiting_for_info.state: ("info", "subjects"),
    SubjectState.waiting_for_personal.state: ("my", "my_marks"),
    SubjectState.waiting_for_class.state: ("class", "class_marks"),
}


async def _render_subject_tab(
    db: Connection,
    tg_id: int,
    subject_id: int,
    subject_name: str,
    tab: str,
    back: str,
) -> tuple[str, object]:
    if tab == "my":
        rows: list[Row] = await get_user_subject_marks(
            db=db, tg_id=tg_id, subject=subject_name
        )
        text: str = format_personal_subject_marks(subject=subject_name, rows=rows)
    elif tab == "class":
        rows: list[Row] = await get_class_subject_marks(db=db, subject=subject_name)
        text: str = format_class_subject_marks(subject=subject_name, rows=rows)
    else:
        info: SubjectInfo = await get_subject_info(
            db=db, tg_id=tg_id, subject=subject_name
        )
        text: str = format_subject_overview(subject=subject_name, info=info)

    kb: InlineKeyboardMarkup = subject_card_kb(
        subject_id=subject_id, active_tab=tab, back=back
    )
    return text, kb


@router.message(Command("subjects"))
@router.callback_query(F.data == "subjects_menu")
async def send_subjects_menu(event: Message | CallbackQuery, reply: ReplyFunc):
    await reply(
        "<b>Меню предметов</b>\n\n"
        "Посмотри топ предметов по успеваемости в классе или узнай информацию о конкретном предмете",
        markup=subjects_menu(),
    )


@router.message(Command("subj"), StateFilter(None))
async def cmd_subj(
    message: Message, state: FSMContext, reply: ReplyFunc, db: Connection
):
    title, target_state, _ = _TAB_CONFIG["info"]
    await ask_subject(
        reply=reply, db=db, state=state, title=title, target_state=target_state
    )


@router.message(Command("my_subject"), StateFilter(None))
async def cmd_my_subj(
    message: Message, state: FSMContext, reply: ReplyFunc, db: Connection
):
    title, target_state, _ = _TAB_CONFIG["my"]
    await ask_subject(
        reply=reply, db=db, state=state, title=title, target_state=target_state
    )


@router.message(Command("class_subject"), StateFilter(None))
async def cmd_class_subj(
    message: Message, state: FSMContext, reply: ReplyFunc, db: Connection
):
    title, target_state, _ = _TAB_CONFIG["class"]
    await ask_subject(
        reply=reply, db=db, state=state, title=title, target_state=target_state
    )


@router.callback_query(SubjectCb.filter(~F.subject_id), StateFilter(None))
async def cb_ask_subject(
    callback: CallbackQuery,
    callback_data: SubjectCb,
    state: FSMContext,
    reply: ReplyFunc,
    db: Connection,
):
    title, target_state, default_back = _TAB_CONFIG.get(
        callback_data.tab, _TAB_CONFIG["info"]
    )
    await state.update_data(back=callback_data.back or default_back)
    await ask_subject(
        reply=reply, db=db, state=state, title=title, target_state=target_state
    )


@router.message(Command("cancel"), StateFilter(SubjectState))
async def cmd_cancel(message: Message, state: FSMContext, reply: ReplyFunc):
    current_state = await state.get_state()
    data = await state.get_data()
    _, default_back = _STATE_TO_CONTEXT.get(current_state, ("info", "subjects"))
    back: str = data.get("back", default_back)

    if back == "my_marks":
        menu = personal_marks_menu()
    elif back == "class_marks":
        menu = class_marks_menu()
    else:
        menu = subjects_menu()

    await reply("Что еще хочешь узнать?", markup=menu)


@router.message(StateFilter(SubjectState), F.text, ~F.text.startswith("/"))
async def on_subject_msg(
    message: Message, state: FSMContext, db: Connection, reply: ReplyFunc
):
    row: Row = await get_canonical_subject_row(db=db, subject=message.text)
    if not row:
        await message.answer(
            "Не нашёл такой предмет. Проверь название или выбери предмет кнопкой ниже."
        )
        return

    current_state = await state.get_state()
    data = await state.get_data()
    tab, default_back = _STATE_TO_CONTEXT.get(current_state, ("info", "subjects"))
    back: str = data.get("back", default_back)

    text, kb = await _render_subject_tab(
        db=db,
        tg_id=message.from_user.id,
        subject_id=int(row["subject_id"]),
        subject_name=row["name"],
        tab=tab,
        back=back,
    )
    await reply(text, markup=kb)


@router.callback_query(SubjectCb.filter(F.subject_id))
async def on_subject_tab_cb(
    callback: CallbackQuery,
    callback_data: SubjectCb,
    db: Connection,
    reply: ReplyFunc,
):
    if callback_data.is_active_tab:
        await callback.answer(
            "Эта кнопка для красоты\nНе тыкай на неё, окей? 👀", show_alert=True
        )
        return

    subject_id = int(callback_data.subject_id)
    subject_name: str = await get_subject_by_id(db=db, subject_id=subject_id)
    if not subject_name:
        await callback.answer("Предмет не найден", show_alert=True)
        return

    text, kb = await _render_subject_tab(
        db=db,
        tg_id=callback.from_user.id,
        subject_id=subject_id,
        subject_name=subject_name,
        tab=callback_data.tab,
        back=callback_data.back,
    )
    await reply(text, markup=kb, do_edit=callback_data.do_edit)


@router.callback_query(F.data == "subjects_lb")
async def cb_subjects_lb(callback: CallbackQuery, db: Connection, reply: ReplyFunc):
    rows: list[Row] = await get_subjects_leaderboard(db=db)
    if not rows:
        await callback.answer("Не удалось получить топ предметов", show_alert=True)
        return

    text: str = format_subjects_leaderboard(rows)
    kb: InlineKeyboardMarkup = subjects_leaderboard_kb()

    await reply(text, markup=kb)
