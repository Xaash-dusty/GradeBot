from aiogram.filters.callback_data import CallbackData


class WorksMenu(CallbackData, prefix="works"):
    is_class: bool = False
    do_edit: bool = False


class WorksPag(CallbackData, prefix="p_works"):
    is_class: bool = False
    is_controls: bool = False
    page: int = 0
    force_reload: bool = False
    do_edit: bool = True
