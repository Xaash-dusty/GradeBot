from aiogram.fsm.state import State, StatesGroup


class PersonalSubjectState(StatesGroup):
    waiting_for_subject = State()


class ClassSubjectState(StatesGroup):
    waiting_for_subject = State()


class SubjectInfoState(StatesGroup):
    waiting_for_subject = State()
