import math
from collections import Counter
from typing import TypedDict

from aiosqlite import Row

GRADE_LABELS = {5: "Пятерок", 4: "Четверок", 3: "Троек", 2: "Двоек", 1: "Единиц"}


class SubjectMarksStatistics(TypedDict):
    subject: str
    marks_str: str
    count: int
    wa_score: float
    ones_count: int
    twos_count: int


class SubjectFinalStatistics(TypedDict):
    subject: str
    avg: float
    wa: float
    final: int
    quantity: int


class MarksSummaryData(TypedDict):
    active: list[SubjectMarksStatistics]
    low_marks: list[tuple[int, str]]
    all_marks: list[int]
    only_fives: list[SubjectMarksStatistics]
    bad_marks: list[SubjectMarksStatistics]


class FinalSummaryData(TypedDict):
    active: list[SubjectFinalStatistics]
    finals: list[int]
    borderline: list[tuple[float, str]]
    low_marks: list[tuple[int, str]]
    total_subjects: int


# ==========================================
# Вспомогательные функции форматирования
# ==========================================


def _short_name(subject: str) -> str:
    """Сокращает название предмета до первого слова."""
    return subject.split()[0]


def _format_list(items: list[str], limit: int | None = 5, shorten: bool = True) -> str:
    """Форматирует список предметов: сокращает названия и обрезает до лимита."""
    if not items:
        return ""

    processed: list[str] = [_short_name(s) if shorten else s for s in items]

    if limit and len(processed) > limit:
        visible: str = ", ".join(processed[:limit])
        return f"{visible} <i>и др.</i>"

    return f"{', '.join(processed)}"


def _format_extremes_with_note(items: list[SubjectFinalStatistics]) -> str:
    """Форматирует список предметов-лидеров и делает пометку, если оценка всего одна."""
    formatted_names: list[str] = []
    for item in items:
        subject: str = item["subject"]
        if item["quantity"] == 1:
            formatted_names.append(f"{subject} <i>(1 оценка)</i>")
        else:
            formatted_names.append(subject)

    return _format_list(formatted_names)


def _build_grades_breakdown(counts: Counter[int]) -> list[str]:
    """Формирует список строк с разбивкой количества оценок по номиналам."""
    lines: list[str] = []
    for grade in (5, 4, 3, 2, 1):
        if counts[grade] > 0:
            lines.append(f"• {GRADE_LABELS[grade]}: <b>{counts[grade]}</b>")
    return lines


def _build_quantity_extremes(items: list[tuple[str, int]]) -> list[str]:
    """Находит и форматирует рекорды по количеству оценок (максимум и минимум)."""
    max_qty: int = max(qty for _, qty in items)
    min_qty: int = min(qty for _, qty in items)

    max_subjs: list[str] = [subj for subj, qty in items if qty == max_qty]
    formatted_max: str = _format_list(max_subjs, limit=4)

    result: list[str] = [
        f"🔥 <b>Больше всего оценок ({max_qty} шт.):</b>\n{formatted_max}"
    ]

    if max_qty != min_qty:
        min_subjs: list[str] = [subj for subj, qty in items if qty == min_qty]
        formatted_min: str = _format_list(min_subjs, limit=4)
        result.append(f"❄️ <b>Меньше всего оценок({min_qty} шт.):</b>\n{formatted_min}")

    return result


# ==========================================
# Блок 1: Текущие оценки
# ==========================================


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


def get_personal_marks_info(rows: list[Row]) -> str:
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
        *_build_grades_breakdown(counts),
    ]
    blocks.append("\n".join(stats_lines))

    # 3. Интересные факты и акценты
    if len(active_subjects) == 1:
        blocks.append("📌 Оценки выставлены только по одному предмету.")
    else:
        qty_pairs: list[tuple[str, int]] = [
            (s["subject"], s["count"]) for s in active_subjects
        ]
        blocks.extend(_build_quantity_extremes(qty_pairs))

    if data["low_marks"]:
        data["low_marks"].sort(key=lambda x: x[0])
        formatted_low: list[str] = [
            f"{_short_name(subj)} (<code>{qty}</code>)"
            for qty, subj in data["low_marks"]
        ]
        blocks.append(
            f"⏳ <b>Мало оценок (меньше 3):</b>\n{_format_list(formatted_low, shorten=False)}"
        )

    if data["only_fives"]:
        data["only_fives"].sort(key=lambda x: x["count"], reverse=True)
        only_fives_names: list[str] = [s["subject"] for s in data["only_fives"]]
        blocks.append(
            f"🏆 <b>Предметы с одними лишь пятерками:</b>\n"
            f"{_format_list(only_fives_names)}"
        )

    if data["bad_marks"]:
        data["bad_marks"].sort(
            key=lambda x: (x["ones_count"], x["twos_count"]), reverse=True
        )
        bad_marks_names: list[str] = [s["subject"] for s in data["bad_marks"]]
        blocks.append(
            f"⚠️ <b>Есть двойки или единицы:</b>\n{_format_list(bad_marks_names)}"
        )

    return "\n\n".join(blocks)


def get_personal_marks_table(rows: list[Row]) -> str:
    subject_len: int = max(*(len(r["subject"].split(" ")[0]) for r in rows), 7)
    marks_len: int = max(*(len(r["marks"]) for r in rows if r["marks"]), 10)

    lines: list[str] = [
        f" № | {'Предмет':<{subject_len}} | {'Оценки':<{marks_len}} | Балл"
    ]

    for n, r in enumerate(rows, start=1):
        sub: str = r["subject"].split()[0]
        marks: str = r["marks"] or "Нет оценок"
        wa_score: float = r["wa_score"]

        lines.append(
            f"{n:2} | {sub:<{subject_len}} | {marks:<{marks_len}} | {f'{wa_score:.2f}' if wa_score else '—'}"
        )

    return f"📚 <b>Твои оценки (таблица)</b>\n\n<pre>{'\n'.join(lines)}</pre>"


# ==========================================
# Блок 2: Итоговые оценки и средний балл
# ==========================================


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
                (wa, f"{_short_name(subject)} (<code>{wa:.2f}</code>)")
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
    lines.extend(_build_quantity_extremes(qty_pairs))

    return lines


def get_personal_final_info(rows: list[Row]) -> str:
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
        *_build_grades_breakdown(counts),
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
            f"{_format_list(formatted_borderline, shorten=False)}"
        )

    if data["low_marks"]:
        data["low_marks"].sort(key=lambda x: x[0])
        formatted_low: list[str] = [
            f"{_short_name(subj)} (<code>{qty}</code>)"
            for qty, subj in data["low_marks"]
        ]
        blocks.append(
            f"⏳ <b>Мало оценок (меньше 3):</b>\n{_format_list(formatted_low, shorten=False)}"
        )

    return "\n\n".join(blocks)


def get_personal_final_table(rows: list[Row]) -> str:
    subject_len: int = max(*(len(r["subject"].split(" ")[0]) for r in rows), 7)
    lines: list[str] = [f" № | {'Предмет':<{subject_len}} |  Ср  | Ср.взвеш | Итог"]

    for n, r in enumerate(rows, start=1):
        subject: str = r["subject"].split()[0]
        avg = float(r["avg_score"] or 0)

        if avg == 0:
            tail: str = f"{'—':<4} | {'—':<8} | —"
        else:
            wa = float(r["wa_score"])
            total: int = math.floor(wa + 0.5)

            tail: str = f"{avg:.2f} | {wa:<8.2f} | {total}"

        lines.append(f"{n:2} | {subject:<{subject_len}} | {tail}")

    return f"🎓 <b>Итоговые оценки (таблица)</b>\n\n<pre>{'\n'.join(lines)}</pre>"
