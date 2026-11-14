from aiogram import Router

from .admin import router as admin_router
from .auth import router as auth_router
from .comments import router as comments_router
from .common import router as common_router
from .fallbacks import router as fallbacks_router
from .marks import router as marks_router
from .moderation import router as moderation_router
from .profile import router as profile_router
from .works import router as works_router

router = Router()

router.include_routers(
    auth_router,
    admin_router,
    moderation_router,
    comments_router,
    common_router,
    profile_router,
    marks_router,
    works_router,
    fallbacks_router,
)
