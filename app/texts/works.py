import html
import math
from datetime import datetime, timedelta, timezone

from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup
from aiosqlite import Connection, Row

from app.database.school.works import get_class_works, get_personal_works
from app.keyboards.works import class_works_kb, personal_works_kb

PERSONAL_WORKS_STATE_KEY = "personal_works_snapshot"
PERSONAL_CONTROLS_STATE_KEY = "personal_controls_snapshot"
PERSONAL_WORKS_PAGE_SIZE = 8

CLASS_WORKS_STATE_KEY = "class_works_snapshot"
CLASS_CONTROLS_STATE_KEY = "class_controls_snapshot"
CLASS_WORKS_PAGE_SIZE = 5

GRADE_BADGES = {5: "🟢", 4: "🟡", 3: "🟠", 2: "🔴", 1: "⚫"}
GRADE_LABELS = {5: "Пятерок", 4: "Четверок", 3: "Троек", 2: "Двоек", 1: "Единиц"}


def _format_header(title: str, page: int, total_pages: int) -> str:
    msk_tz = timezone(timedelta(hours=3))
    today = datetime.now(tz=msk_tz).strftime("%d.%m")

    page_count = pag_explanation = ""
    if total_pages > 1:
        page_count = f"  <code>Стр. {page + 1}/{total_pages}</code>"
        pag_explanation = ". Листай их с помощью кнопок под сообщением"

    return (
        f"📊 <b>{title}</b>{page_count}\n\n"
        f"📅 <i>Сегодня: <b>{today}</b></i>\n"
        f"Работы отсортированы по дате" + pag_explanation
    )


def _format_title(title: str | None, max_len: int = 25) -> str | None:
    if not title or not title.strip() or title.strip() == ".":
        return

    words = title.strip().split()
    if len(words) > max_len:
        cleaned = " ".join(words[:max_len]) + " ..."
    else:
        cleaned = " ".join(words)

    return html.escape(cleaned)


def _format_marks_distribution(work: Row | dict) -> str:
    marks_map = [
        (5, work["c_fives"]),
        (4, work["c_fours"]),
        (3, work["c_threes"]),
        (2, work["c_twos"]),
        (1, work["c_ones"]),
    ]
    # • {GRADE_LABELS[grade]}: <b>{counts[grade]}</b>
    badges = [
        f"{GRADE_BADGES[mark]} {GRADE_LABELS[mark]}: <b>{count}</b>"
        for mark, count in marks_map
        if count > 0
    ]
    return "\n".join(badges)


def _render_personal_works_page(
    works: list[Row] | list[dict], page: int, is_controls: bool
) -> tuple[str, InlineKeyboardMarkup]:
    total_pages: int = max(1, math.ceil(len(works) / PERSONAL_WORKS_PAGE_SIZE))
    page = max(0, min(page, total_pages - 1))

    start: int = page * PERSONAL_WORKS_PAGE_SIZE
    page_works = works[start : start + PERSONAL_WORKS_PAGE_SIZE]
    blocks: list[str] = []

    for work in page_works:
        date: str = datetime.fromisoformat(work["date"]).strftime("%d.%m")
        subject: str = html.escape(work["subject"])
        work_type: str = html.escape(work["type"])
        mark: int = work["mark"]
        weight: int = work["weight"]
        badge: str = GRADE_BADGES[mark]
        title: str | None = _format_title(work["title"])

        note = "❗ " if weight > 1 else ""
        blocks.append(
            f"{badge} <b>{mark}</b> | <b>{subject}</b> · <code>{date}</code>\n"
            f"{note}Тип: <i>{work_type}</i> · Вес: <b>{work['weight']}</b>"
            f"{f'\nТема: {title}' if title else ''}"
        )

    header_title = "Твои кр/ср" if is_controls else "Твои работы"
    header: str = _format_header(header_title, page, total_pages)
    text = f"{header}\n\n" + "\n\n".join(blocks)

    return text, personal_works_kb(page, total_pages, is_controls)


async def get_personal_works_page(
    tg_id: int,
    db: Connection,
    state: FSMContext,
    page: int = 0,
    force_reload: bool = False,
    is_controls: bool = False,
) -> tuple[str, InlineKeyboardMarkup] | None:
    works: list[dict] | None = None
    key: str = PERSONAL_CONTROLS_STATE_KEY if is_controls else PERSONAL_WORKS_STATE_KEY

    if not force_reload:
        data = await state.get_data()
        cached = data.get(key)
        if isinstance(cached, list):
            works = cached

    if works is None:
        rows: list[Row] = await get_personal_works(
            db=db, tg_id=tg_id, is_controls=is_controls
        )
        if not rows:
            return None
        works = [dict(row) for row in rows]
        await state.update_data(**{key: works})

    return _render_personal_works_page(works, page, is_controls)


def _render_class_works_page(
    works: list[Row] | list[dict], page: int, is_controls: bool
) -> tuple[str, InlineKeyboardMarkup]:
    total_pages: int = max(1, math.ceil(len(works) / CLASS_WORKS_PAGE_SIZE))
    page = max(0, min(page, total_pages - 1))

    start: int = page * CLASS_WORKS_PAGE_SIZE
    page_works = works[start : start + CLASS_WORKS_PAGE_SIZE]
    blocks: list[str] = []

    for work in page_works:
        date = datetime.fromisoformat(work["date"]).strftime("%d.%m")
        subject = html.escape(work["subject"])
        work_type: str = html.escape(work["type"])
        title: str | None = _format_title(work["title"])
        distribution: str = _format_marks_distribution(work)

        blocks.append(
            f"<b>{subject}</b> · <code>{date}</code>\n"
            f"⭐ Ср. балл: <b>{work['wa_score']:.2f}</b> · Оценок: <b>{work['c_marks']}</b>\n"
            f"Тип: <i>{work_type}</i> · Вес: <b>{work['weight']}</b>"
            f"{f'\nТема: {title}' if title else ''}"
            f"{f'\n{distribution}' if distribution else ''}"
        )

    header_title = "Кр/ср класса" if is_controls else "Работы класса"
    header = _format_header(header_title, page, total_pages)
    text = f"{header}\n\n" + "\n\n".join(blocks)

    return text, class_works_kb(page, total_pages, is_controls)


async def get_class_works_page(
    db: Connection,
    state: FSMContext,
    page: int = 0,
    force_reload: bool = False,
    is_controls: bool = False,
) -> tuple[str, InlineKeyboardMarkup] | None:
    works: list[dict] | None = None
    key: str = CLASS_CONTROLS_STATE_KEY if is_controls else CLASS_WORKS_STATE_KEY

    if not force_reload:
        data = await state.get_data()
        cached = data.get(key)
        if isinstance(cached, list):
            works = cached

    if works is None:
        rows: list[Row] = await get_class_works(db=db, is_controls=is_controls)
        if not rows:
            return None
        works = [dict(row) for row in rows]
        await state.update_data(**{key: works})

    return _render_class_works_page(works, page, is_controls)
