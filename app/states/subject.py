from aiogram.fsm.state import State, StatesGroup


class SubjectState(StatesGroup):
    waiting_for_info = State()
    waiting_for_personal = State()
    waiting_for_class = State()
