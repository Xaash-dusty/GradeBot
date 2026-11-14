from aiogram.fsm.state import State, StatesGroup


class SettingNewRoleState(StatesGroup):
    tg_id = State()
    role = State()


class ReceivingPasswordState(StatesGroup):
    person_id = State()
