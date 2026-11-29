import html
import math
from collections import Counter
from typing import TypedDict

from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.markdown import hlink
from aiosqlite import Connection, Row

from app.database.school.marks import get_class_marks
from app.keyboards.marks import class_all_marks_kb
from app.utils.formatters import (
    GRADE_BADGES,
    build_grades_distribution,
    build_quantity_extremes,
    format_list,
    short_name,
)


class SubjectMarksStatistics(TypedDict):
    subject: str
    marks_str: str
    count: int
    wa_score: float
    ones_count: int
    twos_count: int


class MarksSummaryData(TypedDict):
    active: list[SubjectMarksStatistics]
    low_marks: list[tuple[int, str]]
    all_marks: list[int]
    only_fives: list[SubjectMarksStatistics]
    bad_marks: list[SubjectMarksStatistics]


def _collect_marks_data(rows: list[Row]) -> MarksSummaryData:
    """Парсит строки из БД и собирает статистику по текущим оценкам."""
    data: MarksSummaryData = {
        "active": [],
        "low_marks": [],
        "all_marks": [],
        "only_fives": [],
        "bad_marks": [],
    }

    for r in rows:
        subject: str = str(r["subject"])
        raw_marks: str | None = r["marks"]

        quantity: int = 0 if raw_marks is None else len(raw_marks.strip().split())

        if quantity < 3:
            data["low_marks"].append((quantity, subject))

        if quantity == 0:
            continue

        marks_list: list[int] = [int(m.strip()) for m in raw_marks.split()]
        data["all_marks"].extend(marks_list)

        ones_count: int = marks_list.count(1)
        twos_count: int = marks_list.count(2)

        subject_obj: SubjectMarksStatistics = {
            "subject": subject,
            "marks_str": ", ".join(map(str, marks_list)),
            "count": len(marks_list),
            "wa_score": float(r["wa_score"]),
            "ones_count": ones_count,
            "twos_count": twos_count,
        }

        data["active"].append(subject_obj)

        if len(marks_list) > 1 and set(marks_list) == {5}:
            data["only_fives"].append(subject_obj)

        if ones_count > 0 or twos_count > 0:
            data["bad_marks"].append(subject_obj)

    return data


def get_personal_marks_text(rows: list[Row]) -> str:
    data: MarksSummaryData = _collect_marks_data(rows)
    active_subjects: list[SubjectMarksStatistics] = data["active"]

    if not active_subjects:
        return (
            "📚 <b>Твои оценки</b>\n\n"
            "Пока здесь пусто — ни одной оценки еще не выставлено."
        )

    blocks: list[str] = ["📚 <b>Твои оценки</b>"]

    # 1. Список предметов и оценок
    subject_lines: list[str] = [
        f"<b>{idx}. {item['subject']} — {item['wa_score']:.2f}</b>\n"
        f"└ <code>{item['marks_str']}</code>"
        for idx, item in enumerate(active_subjects, start=1)
    ]
    blocks.append("\n\n".join(subject_lines))
    blocks.append("——————————————————")

    # 2. Общая сводка по количеству
    total: int = len(data["all_marks"])
    counts: Counter[int] = Counter(data["all_marks"])
    good_percent: int = round(((counts[5] + counts[4]) / total) * 100)

    stats_lines: list[str] = [
        f"📊 <b>Всего оценок:</b> {total} (качество: {good_percent}%)",
        *build_grades_distribution(counts),
    ]
    blocks.append("\n".join(stats_lines))

    # 3. Интересные факты и акценты
    if len(active_subjects) == 1:
        blocks.append("📌 Оценки выставлены только по одному предмету.")
    else:
        qty_pairs: list[tuple[str, int]] = [
            (s["subject"], s["count"]) for s in active_subjects
        ]
        blocks.extend(build_quantity_extremes(qty_pairs))

    if data["low_marks"]:
        data["low_marks"].sort(key=lambda x: x[0])
        formatted_low: list[str] = [
            f"{short_name(subj)} (<code>{qty}</code>)"
            for qty, subj in data["low_marks"]
        ]
        blocks.append(
            f"⏳ <b>Мало оценок (меньше 3):</b>\n{format_list(formatted_low, shorten=False)}"
        )

    if data["only_fives"]:
        data["only_fives"].sort(key=lambda x: x["count"], reverse=True)
        only_fives_names: list[str] = [s["subject"] for s in data["only_fives"]]
        blocks.append(
            f"🏆 <b>Предметы с одними лишь пятерками:</b>\n"
            f"{format_list(only_fives_names)}"
        )

    if data["bad_marks"]:
        data["bad_marks"].sort(
            key=lambda x: (x["ones_count"], x["twos_count"]), reverse=True
        )
        bad_marks_names: list[str] = [s["subject"] for s in data["bad_marks"]]
        blocks.append(
            f"⚠️ <b>Есть двойки или единицы:</b>\n{format_list(bad_marks_names)}"
        )

    return "\n\n".join(blocks)


def get_personal_marks_table(rows: list[Row]) -> str:
    subject_len: int = max(*(len(r["subject"].split(" ")[0]) for r in rows), 7)
    marks_len: int = max(*(len(r["marks"]) for r in rows if r["marks"]), 10)

    lines: list[str] = [
        f" № | {'Предмет':<{subject_len}} | {'Оценки':<{marks_len}} | Балл"
    ]

    for n, r in enumerate(rows, start=1):
        sub: str = short_name(r["subject"])
        marks: str = r["marks"] or "Нет оценок"
        wa_score: float = r["wa_score"]

        lines.append(
            f"{n:2} | {sub:<{subject_len}} | {marks:<{marks_len}} | {f'{wa_score:.2f}' if wa_score else '—'}"
        )

    return f"📚 <b>Твои оценки (таблица)</b>\n\n<pre>{'\n'.join(lines)}</pre>"


class SubjectMark(TypedDict):
    name: str
    score: float


class StudentMarks(TypedDict):
    name: str
    tg_id: int
    subjects: list[SubjectMark]


CLASS_MARKS_STATE_KEY = "class_marks_snapshot"
CLASS_MARKS_PAGE_SIZE = 3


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
            badge: str = GRADE_BADGES.get(final, "⚪")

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
