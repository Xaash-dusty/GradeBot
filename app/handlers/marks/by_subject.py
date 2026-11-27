from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from aiosqlite import Connection, Row

from app.callbacks.subject import SubjectMarksCb
from app.database.school.catalog import get_canonical_subject_name
from app.database.school.marks import get_class_subject_marks, get_user_subject_marks
from app.keyboards.marks import class_marks_menu, personal_marks_menu
from app.keyboards.subjects import subject_marks_kb
from app.middlewares.smart_reply import ReplyFunc
from app.states.subject import ClassSubjectState, PersonalSubjectState
from app.texts.subjects import format_class_subject_info, format_personal_subject_info
from app.utils.subjects import ask_subject

router = Router()


@router.message(Command("my_subject"), StateFilter(None))
@router.callback_query(
    SubjectMarksCb.filter(~(F.subject) & ~(F.is_class)), StateFilter(None)
)
async def cmd_personal_subject(
    event: Message | CallbackQuery,
    reply: ReplyFunc,
    db: Connection,
    state: FSMContext,
    callback_data: SubjectMarksCb | None = None,
):
    await ask_subject(
        reply=reply,
        db=db,
        state=state,
        title="Твои оценки по предмету",
        target_state=PersonalSubjectState.waiting_for_subject,
    )


@router.message(Command("class_subject"), StateFilter(None))
@router.callback_query(
    SubjectMarksCb.filter(~(F.subject) & (F.is_class)), StateFilter(None)
)
async def cmd_class_subject(
    event: Message | CallbackQuery,
    reply: ReplyFunc,
    db: Connection,
    state: FSMContext,
    callback_data: SubjectMarksCb | None = None,
):
    await ask_subject(
        reply=reply,
        db=db,
        state=state,
        title="Оценки класса по предмету",
        target_state=ClassSubjectState.waiting_for_subject,
    )


@router.message(Command("cancel"), StateFilter(ClassSubjectState, PersonalSubjectState))
async def cmd_cancel(message: Message, state: FSMContext, reply: ReplyFunc):
    current_state: str = await state.get_state()
    menu = (
        personal_marks_menu()
        if current_state == PersonalSubjectState.waiting_for_subject.state
        else class_marks_menu()
    )
    await reply("Выбери, куда перейти дальше.", markup=menu)


async def _process_p_subject(
    event: Message | CallbackQuery, raw_subject: str, db: Connection
) -> tuple[str, InlineKeyboardMarkup | None]:
    subject: str | None = await get_canonical_subject_name(db=db, subject=raw_subject)

    if not subject:
        return (
            "Не нашёл такой предмет. Проверь название или выбери предмет кнопкой ниже.",
            None,
        )

    rows: list[Row] = await get_user_subject_marks(
        db=db, tg_id=event.from_user.id, subject=subject
    )

    text: str = format_personal_subject_info(subject=subject, rows=rows)
    keyboard: InlineKeyboardMarkup = subject_marks_kb(subject, is_class=False)

    return text, keyboard


@router.message(
    PersonalSubjectState.waiting_for_subject, F.text, ~F.text.startswith("/")
)
async def on_personal_subject_msg(message: Message, db: Connection, reply: ReplyFunc):
    text, kb = await _process_p_subject(message, message.text, db)
    if kb is None:
        await message.answer(text)
        return

    await reply(text, markup=kb)


@router.callback_query(SubjectMarksCb.filter((F.subject) & ~(F.is_class)))
async def on_personal_subject_cb(
    callback: CallbackQuery,
    callback_data: SubjectMarksCb,
    reply: ReplyFunc,
    db: Connection,
):
    text, kb = await _process_p_subject(callback, callback_data.subject, db)
    if kb is None:
        await callback.answer(text, show_alert=True)
        return

    await reply(text=text, markup=kb)


async def _process_c_subject(
    raw_subject: str, db: Connection
) -> tuple[str, InlineKeyboardMarkup | None]:
    subject: str | None = await get_canonical_subject_name(db=db, subject=raw_subject)

    if not subject:
        return (
            "Не нашёл такой предмет. Проверь название или выбери предмет кнопкой ниже.",
            None,
        )

    rows: list[Row] = await get_class_subject_marks(db=db, subject=subject)

    text: str = format_class_subject_info(subject=subject, rows=rows)
    keyboard: InlineKeyboardMarkup = subject_marks_kb(subject, is_class=True)

    return text, keyboard


@router.message(ClassSubjectState.waiting_for_subject, F.text, ~F.text.startswith("/"))
async def on_class_subject_msg(message: Message, db: Connection, reply: ReplyFunc):
    text, kb = await _process_c_subject(message.text, db)
    if kb is None:
        await message.answer(text)
        return

    await reply(text, markup=kb)


@router.callback_query(SubjectMarksCb.filter((F.subject) & (F.is_class)))
async def on_class_subject_cb(
    callback: CallbackQuery,
    callback_data: SubjectMarksCb,
    reply: ReplyFunc,
    db: Connection,
):
    text, kb = await _process_c_subject(callback_data.subject, db)
    if kb is None:
        await callback.answer(text, show_alert=True)
        return

    await reply(text=text, markup=kb)


# # TODO Возможно этот обработчки можно убрать ведь функция reply убирает клавиатуру
# # и отчищает состояние если пользователь ввел команду = передумал
# @router.message(
#     StateFilter(
#         ClassSubjectState.waiting_for_subject, PersonalSubjectState.waiting_for_subject
#     )
# )
# async def on_invalid_subject(message: Message):
#     if message.text is not None and message.text.startswith("/"):
#         await message.answer(
#             "В данный момент команды недоступны. Чтобы прекратить выбор предмета напиши /cancel"
#         )
#         return
#     await message.answer(
#         "Ты должен ввести имя предмета. Воспользуйся клавиатурой или отмени /cancel"
#     )
