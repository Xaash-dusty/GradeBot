from aiogram import Router

from .auth import router as auth_router
from .comments import router as comments_router
from .common import router as common_router
from .fallbacks import router as fallbacks_router
from .homework import router as homeworks_router
from .marks import router as marks_router
from .profile import router as profile_router
from .special_access import router as special_access_router
from .subjects import router as subjects_router
from .works import router as works_router

router = Router()

router.include_routers(
    auth_router,
    comments_router,
    subjects_router,
    marks_router,
    works_router,
    homeworks_router,
    common_router,
    profile_router,
    special_access_router,
    fallbacks_router,
)
