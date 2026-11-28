from aiogram.filters.callback_data import CallbackData


class SubjectCb(CallbackData, prefix="subj"):
    subject_id: int | None = None
    tab: str = "info"
    back: str = "subjects"
    is_active_tab: bool = False
    do_edit: bool = True
