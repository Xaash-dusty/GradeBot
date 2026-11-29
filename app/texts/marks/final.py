import html
import math
from collections import Counter
from typing import TypedDict

from aiosqlite import Row

from app.utils.formatters import (
    GRADE_BADGES,
    build_grades_distribution,
    build_quantity_extremes,
    format_list,
    short_name,
)


class SubjectFinalStatistics(TypedDict):
    subject: str
    avg: float
    wa: float
    final: int
    quantity: int


class FinalSummaryData(TypedDict):
    active: list[SubjectFinalStatistics]
    finals: list[int]
    borderline: list[tuple[float, str]]
    low_marks: list[tuple[int, str]]
    total_subjects: int


def _format_extremes_with_note(items: list[SubjectFinalStatistics]) -> str:
    """Форматирует список предметов-лидеров и делает пометку, если оценка всего одна."""
    formatted_names: list[str] = []
    for item in items:
        subject: str = item["subject"]
        if item["quantity"] == 1:
            formatted_names.append(f"{subject} <i>(1 оценка)</i>")
        else:
            formatted_names.append(subject)

    return format_list(formatted_names)


def _collect_final_data(rows: list[Row]) -> FinalSummaryData:
    """Парсит строки из БД и рассчитывает предварительные итоги."""
    data: FinalSummaryData = {
        "active": [],
        "finals": [],
        "borderline": [],
        "low_marks": [],
        "total_subjects": 0,
    }

    for r in rows:
        data["total_subjects"] += 1
        subject: str = r["subject"]
        quantity: int = int(r["quantity"] or 0)

        if quantity < 3:
            data["low_marks"].append((quantity, subject))

        if quantity == 0:
            continue

        wa: float = float(r["wa_score"])
        final: int = math.floor(wa + 0.5)
        data["finals"].append(final)

        data["active"].append(
            {
                "subject": subject,
                "quantity": quantity,
                "avg": float(r["avg_score"]),
                "wa": wa,
                "final": final,
            }
        )

        if (4.4 <= wa <= 4.6) or (3.4 <= wa <= 3.6) or (2.4 <= wa <= 2.6):
            data["borderline"].append(
                (wa, f"{short_name(subject)} (<code>{wa:.2f}</code>)")
            )

    return data


def _build_final_extremes(active_subjects: list[SubjectFinalStatistics]) -> list[str]:
    """Формирует блок рекордов по среднему баллу и количеству оценок для итогов."""
    if len(active_subjects) == 1:
        single: SubjectFinalStatistics = active_subjects[0]
        note: str = " (всего 1 оценка)" if single["quantity"] == 1 else ""
        return [
            f"📌 Оценки выставлены только по предмету <b>{single['subject']}</b>{note}."
        ]

    lines: list[str] = []
    max_wa: float = max(s["wa"] for s in active_subjects)
    min_wa: float = min(s["wa"] for s in active_subjects)

    sorted_by_qty: list[SubjectFinalStatistics] = sorted(
        active_subjects, key=lambda x: x["quantity"], reverse=True
    )

    best_subjects: list[SubjectFinalStatistics] = [
        s for s in sorted_by_qty if round(s["wa"], 2) == round(max_wa, 2)
    ]
    worst_subjects: list[SubjectFinalStatistics] = [
        s for s in sorted_by_qty if round(s["wa"], 2) == round(min_wa, 2)
    ]

    lines.append(
        f"📈 <b>Самый высокий балл {max_wa:.2f}:</b>\n"
        f"{_format_extremes_with_note(best_subjects)}"
    )

    if round(max_wa, 2) != round(min_wa, 2):
        lines.append(
            f"📉 <b>Самый низкий балл {min_wa:.2f}:</b>\n"
            f"{_format_extremes_with_note(worst_subjects)}"
        )

    qty_pairs: list[tuple[str, int]] = [
        (s["subject"], s["quantity"]) for s in active_subjects
    ]
    lines.extend(build_quantity_extremes(qty_pairs))

    return lines


def get_personal_final_text(rows: list[Row]) -> str:
    data: FinalSummaryData = _collect_final_data(rows)
    active_subjects: list[SubjectFinalStatistics] = data["active"]

    if not active_subjects:
        return (
            "🎓 <b>Итоговые оценки и средний балл</b>\n\n"
            "Пока здесь пусто — ни одной оценки еще не выставлено."
        )

    blocks: list[str] = ["🎓 <b>Итоговые оценки и средний балл</b>"]

    # 1. Список предметов с оценками
    subject_lines: list[str] = [
        f"<b>{n}. {subj['subject']} — {subj['final']}</b>\n"
        f"├ Ср. балл: <code>{subj['avg']:.2f}</code> | Ср. взвеш: <code>{subj['wa']:.2f}</code>\n"
        f"└ Оценок: <b>{subj['quantity']}</b>"
        for n, subj in enumerate(active_subjects, start=1)
    ]
    blocks.append("\n\n".join(subject_lines))
    blocks.append("——————————————————")

    # 2. Статистика и статус успеваемости
    amount_finals: int = len(active_subjects)
    counts: Counter[int] = Counter(data["finals"])
    good_percent: int = round(((counts[5] + counts[4]) / amount_finals) * 100)
    avg_final_grade: float = sum(data["finals"]) / amount_finals

    status_line: str = ""
    if counts[5] == amount_finals:
        status_line = "\n🌟 <b>Статус:</b> Идешь на отличника!"
    elif counts[3] == 0 and counts[2] == 0 and counts[1] == 0:
        status_line = "\n✨ <b>Статус:</b> Идешь на хорошиста!"

    blocks.append(
        f"🏅 <b>Итоговый средний балл:</b> {avg_final_grade:.2f}{status_line}"
    )

    stats_lines: list[str] = [
        f"📊 <b>Аттестовано предметов:</b> {amount_finals}/{data['total_subjects']} (качество: {good_percent}%)",
        *build_grades_distribution(counts),
    ]
    blocks.append("\n".join(stats_lines))

    # 3. Рекорды и акценты
    blocks.extend(_build_final_extremes(active_subjects))

    # 4. Зоны внимания (спорные баллы и дефицит оценок)
    if data["borderline"]:
        data["borderline"].sort(key=lambda x: x[0])
        formatted_borderline: list[str] = [text for _, text in data["borderline"]]
        blocks.append(
            f"🎯 <b>Спорный балл:</b>\n"
            f"{format_list(formatted_borderline, shorten=False)}"
        )

    if data["low_marks"]:
        data["low_marks"].sort(key=lambda x: x[0])
        formatted_low: list[str] = [
            f"{short_name(subj)} (<code>{qty}</code>)"
            for qty, subj in data["low_marks"]
        ]
        blocks.append(
            f"⏳ <b>Мало оценок (меньше 3):</b>\n{format_list(formatted_low, shorten=False)}"
        )

    return "\n\n".join(blocks)


def get_personal_final_table(rows: list[Row]) -> str:
    subject_len: int = max(*(len(r["subject"].split(" ")[0]) for r in rows), 7)
    lines: list[str] = [f" № | {'Предмет':<{subject_len}} |  Ср  | Ср.взвеш | Итог"]

    for n, r in enumerate(rows, start=1):
        subject: str = short_name(r["subject"])
        avg = float(r["avg_score"] or 0)

        if avg == 0:
            tail: str = f"{'—':<4} | {'—':^8} | —"
        else:
            wa = float(r["wa_score"])
            total: int = math.floor(wa + 0.5)
            badge: str = GRADE_BADGES.get(total, "⚪")

            tail: str = f"{avg:.2f} | {wa:^8.2f} | {total} {badge}"

        lines.append(f"{n:2} | {subject:<{subject_len}} | {tail}")

    return f"🎓 <b>Итоговые оценки (таблица)</b>\n\n<pre>{'\n'.join(lines)}</pre>"


def get_class_final_text(rows: list[Row]) -> str:
    blocks: list[str] = ["<b>📊 Твоя успеваемость на фоне класса</b>"]

    for r in rows:
        subject: str = html.escape(str(r["subject"]))
        class_avg: float | None = r["class_avg"]
        my_avg: float | None = r["my_avg"]

        if class_avg is None:
            details = "⏳ Пока нет оценок"
        elif my_avg is None:
            details = f"👥 Средний балл класса: <b>{float(class_avg):.2f}</b>\nУ тебя пока нет оценок"
        else:
            class_score = round(float(class_avg), 2)
            my_score = round(float(my_avg), 2)
            diff: float = round(my_score - class_score, 2)

            if diff > 0:
                emoji = "💎" if diff > 0.65 else "🟢"
                result = f"{emoji} Выше среднего на <b>+{diff}</b>"
            elif diff < 0:
                emoji = "🔴" if diff < -0.65 else "🟡"
                result = f"{emoji} Ниже среднего на <b>{diff}</b>"
            else:
                result = "⚪️ На уровне среднего балла класса"

            details = (
                f"👥 Класс: <b>{class_score}</b> • 👤 Ты: <b>{my_score}</b>\n{result}"
            )

        blocks.append(f"<b>{subject}</b>\n{details}")

    blocks.append(
        "ℹ️ <i>Средний балл класса рассчитан по всем оценкам с учётом веса работ, "
        "в том числе учеников, которые не подключили аккаунт к боту.</i>"
    )

    return "\n\n".join(blocks)
