from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message


class RoleFilter(BaseFilter):
    def __init__(self, allowed_roles: list[str]):
        self.allowed_roles = allowed_roles

    async def __call__(self, event: Message | CallbackQuery, role: str) -> bool:
        return role in self.allowed_roles
