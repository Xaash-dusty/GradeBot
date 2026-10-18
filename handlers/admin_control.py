from aiogram import Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from filters.roles_filter import RoleFilter

router = Router()
router.message.filter(RoleFilter(allowed_roles=["admin"]))
router.callback_query.filter(RoleFilter(allowed_roles=["admin"]))


@router.message(Command("admin"))
async def cmd_admin(event: Message | CallbackQuery):
    await event.answer("Админская панель")