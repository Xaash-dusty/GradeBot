import math
from collections import Counter
from typing import TypedDict

from aiosqlite import Row


class SubjectMarksStatistics(TypedDict):
    subject: str
    marks_str: str
    count: int
    wa_score: float


def _format_subjects(subjects: list[str], short: bool = False) -> str:
    """Склоняет слово 'предмет' и оборачивает названия в жирный шрифт."""
    if len(subjects) == 1:
        return f"{'по предмету ' if not short else ''}{subjects[0]}"

    short_subjects: list[str] = [s.split()[0] for s in subjects]
    return f"{'по предметам ' if not short else ''}{', '.join(short_subjects)}"


def get_personal_marks_info(rows: list[Row]) -> str:
    active_subjects: list[SubjectMarksStatistics] = []
    empty_subjects: list[str] = []
    all_marks: list[int] = []

    only_fives: list[str] = []
    bad_marks_subjects: list[str] = []

    for r in rows:
        subject: str = str(r["subject"])
        raw_marks: str | None = r["marks"]

        # Пропускаем предметы без оценок, но запоминаем их для статистики
        if not raw_marks or not str(raw_marks).strip():
            empty_subjects.append(subject.split()[0])
            continue

        marks_list: list[int] = [int(m.strip()) for m in raw_marks.split()]
        all_marks.extend(marks_list)

        active_subjects.append(
            {
                "subject": subject,
                "marks_str": ", ".join(map(str, marks_list)),
                "count": len(marks_list),
                "wa_score": r["wa_score"],
            }
        )

        # Аналитика по конкретному предмету
        if len(marks_list) > 1 and set(marks_list) == {5}:
            only_fives.append(subject.split()[0])

        if 1 in marks_list or 2 in marks_list:
            bad_marks_subjects.append(subject.split()[0])

    if not active_subjects:
        return (
            "📚 <b>Твои оценки</b>\n\n"
            "Пока здесь пусто — ни одной оценки еще не выставлено."
        )

    blocks: list[str] = ["📚 <b>Твои оценки</b>\n"]

    # 1. Список предметов и оценок (компактный вид)
    subject_lines: list[str] = []
    for idx, item in enumerate(active_subjects, start=1):
        subject_lines.append(
            f"<b>{idx}. {item['subject']} — {item['wa_score']:.2f}</b>\n└ <code>{item['marks_str']}</code>"
        )
    blocks.append("\n".join(subject_lines))

    blocks.append("——————————————————")

    # 2. Общая сводка по количеству
    total: int = len(all_marks)
    counts: Counter[int] = Counter(all_marks)
    good_percent: int = round(((counts[5] + counts[4]) / total) * 100)

    grade_labels: dict[int, str] = {
        5: "Пятерок",
        4: "Четверок",
        3: "Троек",
        2: "Двоек",
        1: "Единиц",
    }

    stats_lines: list[str] = [
        f"📊 <b>Всего оценок:</b> {total} (качество: {good_percent}%)"
    ]
    for grade in (5, 4, 3, 2, 1):
        if counts[grade] > 0:
            stats_lines.append(f"• {grade_labels[grade]}: <b>{counts[grade]}</b>")

    blocks.append("\n".join(stats_lines))

    # 3. Интересные факты и акценты
    if len(active_subjects) == 1:
        blocks.append("📌 Оценки выставлены только по одному предмету.")
    else:
        max_subj: SubjectMarksStatistics = max(
            active_subjects, key=lambda x: x["count"]
        )
        min_subj: SubjectMarksStatistics = min(
            active_subjects, key=lambda x: x["count"]
        )

        blocks.append(
            f"🔥 <b>Больше всего оценок</b> — {_format_subjects([max_subj['subject']], True)}"
            f" ({max_subj['count']} шт.)"
        )
        if max_subj["count"] != min_subj["count"]:
            blocks.append(
                f"❄️ <b>Меньше всего</b> — {_format_subjects([min_subj['subject']], True)}"
                f" ({min_subj['count']} шт.)"
            )

    if empty_subjects:
        blocks.append(f"📭 <b>Пока нет оценок:</b>\n{', '.join(empty_subjects)}")

    if only_fives:
        blocks.append(
            f"🏆 <b>Предметы с одними лишь пятерками:</b>\n{', '.join(only_fives)}"
        )

    if bad_marks_subjects:
        blocks.append(
            f"⚠️ <b>Есть двойки или единицы:</b>\n{', '.join(bad_marks_subjects)}"
        )

    return "\n\n".join(blocks)


class SubjectFinalStatistics(TypedDict):
    subject: str
    avg: float
    wa: float
    final: int
    quantity: int


def _format_extremes_with_note(items: list[SubjectFinalStatistics]) -> str:
    """Форматирует список предметов-лидеров и делает пометку, если оценка всего одна."""
    formatted_names: list[str] = []
    for item in items:
        subject: str = item["subject"].split()[0]
        if item["quantity"] == 1:
            formatted_names.append(f"{subject} <i>(1 оценка)</i>")
        else:
            formatted_names.append(f"{subject}")

    return f"{', '.join(formatted_names)}"


def get_personal_final_info(rows: list[Row]) -> str:
    active_subjects: list[SubjectFinalStatistics] = []
    empty_subjects: list[str] = []
    finals: list[int] = []
    borderline_subjects: list[str] = []

    for r in rows:
        subject: str = r["subject"]
        quantity: int | None = r["quantity"]

        if not quantity:
            empty_subjects.append(subject.split()[0])
            continue

        wa = r["wa_score"]
        final: int = math.floor(float(wa) + 0.5)
        finals.append(final)

        active_subjects.append(
            {
                "subject": subject,
                "quantity": quantity,
                "avg": r["avg_score"],
                "wa": wa,
                "final": final,
            }
        )

        if (4.4 <= wa <= 4.6) or (3.4 <= wa <= 3.6):
            borderline_subjects.append(subject.split()[0])

    if not active_subjects:
        return (
            "📚 <b>Все твои оценки</b>\n\n"
            "Пока здесь пусто — ни одной оценки еще не выставлено."
        )

    blocks: list[str] = ["🎓 <b>Итоговые оценки и средний балл</b>"]

    # 1. Список предметов с оценками
    for n, subj in enumerate(active_subjects, start=1):
        blocks.append(
            f"<b>{n}. {subj['subject']} — {subj['final']}</b>\n"
            f"├ Ср. балл: <code>{subj['avg']:.2f}</code> | Ср. взвеш: <code>{subj['wa']:.2f}</code>\n"
            f"└ Оценок: <b>{subj['quantity']}</b>"
        )
    blocks.append("——————————————————")

    # 2. Статистика и количество финальных оценок
    amount_finals: int = len(active_subjects)
    counts: Counter[int] = Counter(finals)
    good_percent: int = round(((counts[5] + counts[4]) / amount_finals) * 100)
    avg_final_grade: float = sum(finals) / amount_finals

    grade_labels: dict[int, str] = {
        5: "Пятерок",
        4: "Четверок",
        3: "Троек",
        2: "Двоек",
        1: "Единиц",
    }

    blocks.append(f"🏅 <b>Средний итоговый балл:</b> {avg_final_grade:.2f}")

    stats_lines: list[str] = [
        f"📊 <b>Аттестовано предметов:</b> {amount_finals}/{amount_finals + len(empty_subjects)} (качество: {good_percent}%)",
    ]
    for grade in (5, 4, 3, 2, 1):
        if counts[grade] > 0:
            stats_lines.append(f"• {grade_labels[grade]}: <b>{counts[grade]}</b>")

    blocks.append("\n".join(stats_lines))

    # 3. Факты и доп. информация
    if len(active_subjects) == 1:
        single = active_subjects[0]
        note = " (всего 1 оценка)" if single["quantity"] == 1 else ""
        blocks.append(
            f"📌 Оценки выставлены только по предмету <b>{single['subject']}</b>{note}."
        )
    else:
        max_wa: float = max(s["wa"] for s in active_subjects)
        min_wa: float = min(s["wa"] for s in active_subjects)

        sorted_subjects: list[SubjectFinalStatistics] = sorted(
            active_subjects, key=lambda x: x["quantity"], reverse=True
        )

        best_subjects: list[SubjectFinalStatistics] = [
            s for s in sorted_subjects if s["wa"] == max_wa
        ]
        worst_subjects: list[SubjectFinalStatistics] = [
            s for s in sorted_subjects if s["wa"] == min_wa
        ]

        blocks.append(
            f"🔥 <b>Самый высокий балл {max_wa:.2f}:</b>\n{_format_extremes_with_note(best_subjects)}"
        )

        if max_wa != min_wa:
            blocks.append(
                f"❄️ <b>Самый низкий балл {min_wa:.2f}:</b>\n{_format_extremes_with_note(worst_subjects)}"
            )

        # Находим рекорды по количеству оценок
        max_qty: int = max(s["quantity"] for s in active_subjects)
        min_qty: int = min(s["quantity"] for s in active_subjects)

        most_marks_subjs: list[str] = [
            s["subject"] for s in active_subjects if s["quantity"] == max_qty
        ]
        least_marks_subjs: list[str] = [
            s["subject"] for s in active_subjects if s["quantity"] == min_qty
        ]

        blocks.append(
            f"📈 <b>Больше всего оценок</b> {_format_subjects(most_marks_subjs)} ({max_qty} шт.)"
        )
        if max_qty != min_qty:
            blocks.append(
                f"📉 <b>Меньше всего</b> — {_format_subjects(least_marks_subjs)} ({min_qty} шт.)"
            )

    if borderline_subjects:
        blocks.append(f"🎯 <b>Спорный балл</b>:\n{', '.join(borderline_subjects)}")

    if empty_subjects:
        blocks.append(f"📭 <b>Пока нет оценок:</b>\n{', '.join(empty_subjects)}")

    return "\n\n".join(blocks)
