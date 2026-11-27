from aiogram.filters.callback_data import CallbackData


class SubjectMarksCb(CallbackData, prefix="sub_marks"):
    is_class: bool
    subject: str | None = None


class SubjectInfoCb(CallbackData, prefix="subject"):
    subject: str | None = None