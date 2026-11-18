import html
import math
from datetime import datetime

from aiosqlite import Row

from app.utils.formatters import pluralize


def _format_student_names(rows: list[Row]) -> str:
    """Форматирует список имен учеников, аккуратно группируя анонимов."""
    named: list[str] = [html.escape(str(r["name"])) for r in rows if not r["is_anon"]]
    anon_count: int = sum(1 for r in rows if r["is_anon"])

    parts: list[str] = named.copy()
    if anon_count == 1:
        parts.append("Аноним")
    elif anon_count > 1:
        parts.append(f"Аноним ({anon_count} чел.)")

    return ", ".join(parts)


def _calculate_score(
    weighted_sum: float, total_weight: float, count_fours: int
) -> float:
    """Высчитывает балл при получении конкретного количества четверок"""
    return round((weighted_sum + 4 * count_fours) / (total_weight + count_fours), 2)


def _calculate_improvement_hint(
    weighted_sum: float, total_weight: float, current_wa: float
) -> str:
    """Рассчитывает, какие оценки нужны для повышения балла или какой есть запас."""
    # Если уже идет пятерка (4.50 и выше) — считаем запас прочности до 4.50
    if current_wa >= 4.5:
        # Сколько четверок (весом 1) можно получить, чтобы wa остался >= 4.5
        # (weighted_sum + 4 * n) / (total_weight + n) >= 4.5  =>  n <= (weighted_sum - 4.5 * total_weight) / 0.5 (знаменатель > 0)
        safe_fours: int = math.floor((weighted_sum - 4.5 * total_weight) / 0.5)
        if safe_fours > 0:
            safe_score: float = _calculate_score(weighted_sum, total_weight, safe_fours)
            count_fives: str = pluralize(
                number=safe_fours, one="четверку", two="четверки", many="четверок"
            )
            return (
                f"🛡 Даже если ты получишь <b>{count_fives}</b>, твой балл "
                f"останется в пределах пятерки (<i>{safe_score}</i>)"
            )
        fallen_score: float = _calculate_score(weighted_sum, total_weight, 1)
        return f"⚠️ Если ты получишь еще 1 четверку, твой балл опустится до <i>{fallen_score}</i>"

    # Определяем ближайшую цель (3.50 для четвёрки, 4.50 для пятёрки, 2.50 для тройки)
    if current_wa < 2.5:
        target_score, target_grade = 2.5, 3
    elif current_wa < 3.5:
        target_score, target_grade = 3.5, 4
    else:
        target_score, target_grade = 4.5, 5

    # Формула для оценки 5 (максимальный буст):
    # (weighted_sum + 5 * w) / (total_weight + w) >= target_score
    # w * (5 - target_score) >= target_score * total_weight - weighted_sum
    needed_weight: float = (target_score * total_weight - weighted_sum) / (
        5.0 - target_score
    )

    fives_w1: int = math.ceil(needed_weight)
    fives_w2: int = math.ceil(needed_weight / 2.0)

    if fives_w1 <= 0:
        return ""

    future_score1: float = round(
        (weighted_sum + 5 * fives_w1) / (total_weight + fives_w1), 2
    )

    if fives_w1 == 1:
        return (
            f"🎯 Для получения «{target_grade}» в четверть, тебе нужно заработать"
            f" всего <b>1 пятерку</b>, и тогда балл станет <i>{future_score1}</i>"
        )

    count_fives: str = pluralize(
        number=fives_w1, one="пятерку", two="пятерки", many="пятерок"
    )
    hint: str = (
        f"🎯 Для получения «{target_grade}» в четверть, тебе нужно заработать"
        f" <b>{count_fives}</b> чтобы достичь балла <i>{future_score1}</i>"
    )
    if fives_w2 < fives_w1:
        future_score2: float = round(
            (weighted_sum + 10 * fives_w2) / (total_weight + fives_w2 * 2), 2
        )
        count_works: str = pluralize(
            number=fives_w2,
            one="самостоятельной",
            two="самостоятельных",
            many="самостоятельных",
        )
        hint += f". Или получи пятерку на {count_works}, тогда твой балл станет <i>{future_score2}</i>"

    return hint + "."


def format_personal_subject_info(subject: str, rows: list[Row]) -> str:
    """Формирует подробный отчет по личным оценкам ученика по конкретному предмету."""
    if not rows:
        return f"📚 <b>Твои оценки. {html.escape(subject)}</b>\n\nПока нет оценок по этому предмету."

    marks: list[int] = [int(r["mark"]) for r in rows]
    weights: list[float] = [float(r["weight"]) for r in rows]

    average: float = sum(marks) / len(marks)
    total_weight: float = sum(weights)
    weighted_sum: float = sum(m * w for m, w in zip(marks, weights))
    weighted_average: float = weighted_sum / total_weight
    projected_final: int = math.floor(weighted_average + 0.5)

    blocks: list[str] = [f"📚 <b>Твои оценки. {html.escape(subject)}</b>"]

    # 1. Сводка и прогноз
    summary_lines: list[str] = [
        f"🎓 <b>Итоговая оценка:</b> {projected_final} (балл: <code>{weighted_average:.2f}</code>)",
        f"📊 <b>Средний балл:</b> <code>{average:.2f}</code> (всего оценок: <b>{len(marks)}</b>)",
    ]

    hint: str = _calculate_improvement_hint(
        weighted_sum, total_weight, weighted_average
    )
    if hint:
        summary_lines.append(hint)

    blocks.append("\n\n".join(summary_lines))
    blocks.append("——————————————————")

    # 2. Компактный список оценок
    mark_lines: list[str] = [
        "<i>Темы уроков могут отличаться от реальных (на это я повлиять не могу).</i>"
    ]
    for r in rows:
        mark_val: int = int(r["mark"])
        weight: float = float(r["weight"])
        date_str: str = datetime.fromisoformat(str(r["date"])).strftime("%d.%m")

        # Визуальные маркеры для важных работ и плохих оценок
        badge: str = ""
        if mark_val <= 2:
            badge = " 🔸"
        elif weight >= 2.0:
            badge = " ⚡"

        weight_label: str = f"<b>×{weight:g}</b>" if weight > 1.0 else f"×{weight:g}"
        mark_lines.append(
            f"<b>{mark_val}</b>{badge} · 🗓 {date_str} · вес {weight_label} — "
            f"<i>{html.escape(str(r['type']))}</i>\n"
            f"Тема: {html.escape(str(r['title']))}"
        )

    blocks.append("\n\n".join(mark_lines))
    return "\n\n".join(blocks)


def format_class_subject_info(subject: str, rows: list[Row]) -> str:
    """Формирует отчет по оценкам всего класса с общим средним баллом и лидерами."""
    if not rows:
        return (
            f"📚 <b>Оценки класса. {html.escape(subject)}</b>\n\nПока нет оценок по этому предмету."
        )

    # Истинный средний балл класса по всем оценкам с учетом их весов
    weighted_sum: float = sum(float(r["weighted_sum"]) for r in rows)
    total_weight: float = sum(float(r["total_weight"]) for r in rows)
    avg: float = weighted_sum / total_weight

    blocks: list[str] = [
        f"📚 <b>Оценки класса. {html.escape(subject)}</b>",
        (
            f"👥 <b>Учеников с оценками:</b> {len(rows)}\n"
            f"📈 <b>Средний балл среди них:</b> <code>{avg:.2f}</code>"
        ),
        "——————————————————",
    ]

    # Список учеников (компактный нумерованный вид)
    student_lines: list[str] = []
    for idx, r in enumerate(rows, start=1):
        student_lines.append(
            f"<b>{idx}. {html.escape(str(r['name']))}</b> — "
            f"<code>{float(r['wa_score']):.2f}</code>\n"
            f"└ <code>{r['marks']}</code>"
        )
    blocks.append("\n\n".join(student_lines))

    # Поиск всех лидеров и отстающих по округленному баллу
    rounded_scores: list[float] = [round(float(r["wa_score"]), 2) for r in rows]
    max_score: float = max(rounded_scores)
    min_score: float = min(rounded_scores)

    if len(rows) > 1 and max_score != min_score:
        best_rows: list[Row] = [
            r for r in rows if round(float(r["wa_score"]), 2) == max_score
        ]
        worst_rows: list[Row] = [
            r for r in rows if round(float(r["wa_score"]), 2) == min_score
        ]

        best_names: str = _format_student_names(best_rows)
        worst_names: str = _format_student_names(worst_rows)

        blocks.append(
            f"🥇 <b>Самый высокий балл ({max_score:.2f}):</b> {best_names}\n"
            f"Самый низкий балл ({min_score:.2f}): {worst_names}"
        )

    blocks.append(
        "<i>Показаны только ученики, подключившие аккаунт к боту. "
        "Средний балл рассчитан по их оценкам.</i>"
    )
    return "\n\n".join(blocks)
