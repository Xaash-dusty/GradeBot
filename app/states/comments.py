from aiogram.fsm.state import State, StatesGroup


class LeaveCommentState(StatesGroup):
    content = State()


class CommentDeleteState(StatesGroup):
    comment_id = State()
