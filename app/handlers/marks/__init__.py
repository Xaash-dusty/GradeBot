from aiogram import Router

from .by_subject import router as subject_router
from .final import router as final_router
from .overview import router as overview_router

router = Router()

router.include_routers(
    overview_router,
    final_router,
    subject_router,
)
