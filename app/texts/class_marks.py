import html
import math
from typing import TypedDict

from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.markdown import hlink
from aiosqlite import Connection, Row

from app.database.school.marks import get_class_marks
from app.keyboards.marks import class_all_marks_kb


class SubjectMark(TypedDict):
    name: str
    score: float


class StudentMarks(TypedDict):
    name: str
    tg_id: int
    subjects: list[SubjectMark]


CLASS_MARKS_STATE_KEY = "class_marks_snapshot"
CLASS_MARKS_PAGE_SIZE = 3
GRADE_BADGES = {5: "🟢", 4: "🟡", 3: "🟠", 2: "🔴", 1: "⚫"}


def _format_header(title: str, page: int, total_pages: int) -> str:
    page_count = pag_explanation = ""
    if total_pages > 1:
        page_count = f"  <code>Стр. {page + 1}/{total_pages}</code>"
        pag_explanation = ". Листай их с помощью кнопок под сообщением"

    return (
        f"📊 <b>{title}</b>{page_count}\n\n"
        f"В списке только ученики зарегистрированные в боте{pag_explanation}\n"
        "Они отсортированы по итоговому среднему баллу"
    )


def _group_class_marks(rows: list[Row]) -> list[StudentMarks]:
    """Группирует оценки по ученикам для отображения и сохранения между страницами."""
    students: dict[int, StudentMarks] = {}

    for r in rows:
        person_id = int(r["person_id"])
        student = students.setdefault(
            person_id,
            {
                "name": str(r["name"]),
                "tg_id": int(r["tg_id"]),
                "subjects": [],
            },
        )
        student["subjects"].append(
            {
                "name": str(r["subject"]),
                "score": float(r["wa_score"]),
            }
        )

    return list(students.values())


def _render_class_marks_page(
    students: list[StudentMarks], page: int
) -> tuple[str, InlineKeyboardMarkup]:
    total_pages: int = max(1, math.ceil(len(students) / CLASS_MARKS_PAGE_SIZE))
    page: int = max(0, min(page, total_pages - 1))

    start: int = page * CLASS_MARKS_PAGE_SIZE
    page_students: list[StudentMarks] = students[start : start + CLASS_MARKS_PAGE_SIZE]
    blocks: list[str] = []

    for student in page_students:
        raw_name: str = student["name"].strip()
        subjects: list[StudentMarks] = student["subjects"]
        finals: list[int] = []
        subject_lines: list[str] = []

        for subject in subjects:
            subject_name: str = html.escape(subject["name"])
            score: float = subject["score"]
            final: int = math.floor(score + 0.5)
            badge: str = GRADE_BADGES[final]

            finals.append(final)
            subject_lines.append(
                f"{badge} {subject_name} — <code>{score:.2f}</code> → <b>{final}</b>"
            )

        subject_lines.append(
            f"\n🏅 <b>Итоговый средний балл:</b> {sum(finals) / len(finals):.2f}"
        )

        if raw_name.lower() == "аноним":
            header = "🕵️ <b>Аноним</b>"
        else:
            link: str = hlink(raw_name, f"tg://user?id={student['tg_id']}")
            header = f"👤 <b>{link}</b>"

        card = f"<blockquote>{header}\n{'\n'.join(subject_lines)}</blockquote>"
        blocks.append(card)

    header: str = _format_header("Оценки класса", page, total_pages)
    text = f"{header}\n\n" + "\n\n".join(blocks)

    return text, class_all_marks_kb(page, total_pages)


async def get_class_marks_page(
    db: Connection,
    state: FSMContext,
    page: int = 0,
    force_reload: bool = False,
) -> tuple[str, InlineKeyboardMarkup] | None:
    """Загружает оценки (из кэша FSM или БД) и рендерит нужную страницу."""
    students: list[StudentMarks] | None = None

    if not force_reload:
        data = await state.get_data()
        cached = data.get(CLASS_MARKS_STATE_KEY)
        if isinstance(cached, list):
            students = cached

    if students is None:
        rows: list[Row] = await get_class_marks(db=db)
        if not rows:
            return None
        students = _group_class_marks(rows)
        await state.update_data(**{CLASS_MARKS_STATE_KEY: students})

    return _render_class_marks_page(students, page)
