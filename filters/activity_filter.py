from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message


class IsActiveFilter(BaseFilter):
    async def __call__(self, event: Message | CallbackQuery, status: str):
        return status == "active"