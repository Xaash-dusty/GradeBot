from aiogram.filters.callback_data import CallbackData


class PersonalWorksPag(CallbackData, prefix="p_works"):
    is_controls: bool
    page: int = 0
    force_reload: bool = False


class ClassWorksPag(CallbackData, prefix="c_works"):
    is_controls: bool
    page: int = 0
    force_reload: bool = False
