from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.callbacks.subject import SubjectCb
from app.callbacks.works_pag import PersonalWorksPag


def change_mark_kb(subject: str, subject_id: int):
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(
            text="Последние оценки",
            callback_data=PersonalWorksPag(
                is_controls=False, force_reload=True, do_edit=False
            ).pack(),
            style=ButtonStyle.SUCCESS,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text=f"{subject.split()[0]}. Оценки",
            callback_data=SubjectCb(
                subject_id=subject_id, tab="my", back="my_marks", do_edit=False
            ).pack(),
            style=ButtonStyle.PRIMARY,
        )
    )

    return builder.as_markup()
