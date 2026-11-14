from aiogram.fsm.state import State, StatesGroup


class BanUserState(StatesGroup):
    tg_id = State()
    cause = State()


class UnbanUserState(StatesGroup):
    tg_id = State()
