from aiogram.filters.callback_data import CallbackData


class MarksMenu(CallbackData, prefix="marks"):
    is_class: bool = False
    do_edit: bool = False


class PersonalMarksView(CallbackData, prefix="p_marks"):
    is_final: bool = False
    is_table: bool = False


class ClassMarksPag(CallbackData, prefix="c_marks"):
    page: int = 0
    force_reload: bool = False