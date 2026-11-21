import math
from datetime import datetime, timedelta, timezone

from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup
from aiosqlite import Connection, Row

from app.database.school.works import get_personal_works
from app.keyboards.works import personal_works_kb

WORKS_STATE_KEY = "works_snapshot"
WORKS_PAGE_SIZE = 7


def _render_personal_works_page(
    works: list[Row], page: int
) -> tuple[str, InlineKeyboardMarkup]:
    total_pages: int = max(1, math.ceil(len(works) / WORKS_PAGE_SIZE))
    page: int = max(0, min(page, total_pages - 1))

    start: int = page * WORKS_PAGE_SIZE
    page_works: list[Row] = works[start : start + WORKS_PAGE_SIZE]
    blocks: list[str] = []

    for work in page_works:
        date: str = datetime.fromisoformat(work["date"]).strftime("%d.%m")
        title_words: list[str] = work["title"].strip().split()
        if len(title_words) > 36:
            title = " ".join(title_words[:36]) + "..."
        else:
            title = " ".join(title_words)

        blocks.append(
            f"📊 <b>{work['subject']}  |  🗓 {date}\n"
            f"└ Оценка: {work['mark']}</b>   (вес: {work['weight']})\n"
            f"└ <i>Тип:</i> {work['type']}\n"
            f"└ <i>Тема:</i> {title}"
        )

    msk_tz = timezone(timedelta(hours=3))
    today = datetime.now(tz=msk_tz).strftime("%d.%m")
    text = (
        f"📊 <b>Твои работы</b>  <code>Стр. {page + 1}/{total_pages}</code>\n"
        + f"<i>Сегодняшнее число {today}</i>\n\n"
        + "\n\n".join(blocks)
    )

    return text, personal_works_kb(page, total_pages)


async def get_personal_works_page(
    tg_id: int,
    db: Connection,
    state: FSMContext,
    page: int = 0,
    force_reload: bool = False,
) -> tuple[str, InlineKeyboardMarkup] | None:
    """Загружает работы (из кэша FSM или БД) и рендерит нужную страницу."""
    works: list[Row] | None = None

    if not force_reload:
        data = await state.get_data()
        cached: list[Row] | None = data.get(WORKS_STATE_KEY)
        if isinstance(cached, list):
            works: list[Row] = cached

    if works is None:
        works: list[Row] = await get_personal_works(db=db, tg_id=tg_id)
        if not works:
            return None
        await state.update_data(**{WORKS_STATE_KEY: works})

    return _render_personal_works_page(works, page)
