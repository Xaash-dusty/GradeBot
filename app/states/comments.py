from aiogram.fsm.state import State, StatesGroup


class LeaveCommentState(StatesGroup):
    content = State()


class OwnCommentDeleteState(StatesGroup):
    comment_id = State()


class AnyCommentDeleteState(StatesGroup):
    comment_id = State()