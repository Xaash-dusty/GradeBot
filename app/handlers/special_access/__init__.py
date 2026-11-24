from aiogram import Router

from .admin import router as admin_router
from .bot_data import router as bot_data_router
from .moderation import router as moderation_router

router = Router()

router.include_routers(bot_data_router, moderation_router, admin_router)
