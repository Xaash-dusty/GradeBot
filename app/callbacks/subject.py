from aiogram.filters.callback_data import CallbackData


class PersonalSubjectCb(CallbackData, prefix="p_sub"):
    subject: str | None = None


class ClassSubjectCb(CallbackData, prefix="c_sub"):
    subject: str | None = None