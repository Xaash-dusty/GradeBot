from collections import Counter
from datetime import timedelta

GRADE_BADGES = {5: "🟢", 4: "🟡", 3: "🟠", 2: "🔴", 1: "⚫"}
GRADE_LABELS = {5: "Пятерок", 4: "Четверок", 3: "Троек", 2: "Двоек", 1: "Единиц"}
WEEKDAYS_SHORT = {
    "1": "Пн",
    "2": "Вт",
    "3": "Ср",
    "4": "Чт",
    "5": "Пт",
    "6": "Сб",
    "0": "Вс",
}


def pluralize(number: int, one: str, two: str, many: str) -> str:
    """
    Выбирает правильную форму слова в зависимости от числа.
    one: форма для 1 (например, "оценка")
    two: форма для 2 (например, "оценки")
    many: форма для 5 (например, "оценок")
    """

    n = abs(number) % 100
    n1 = n % 10

    if 10 < n < 15:
        return f"{number} {many}"
    if n1 == 1:
        return f"{number} {one}"
    if 1 < n1 < 5:
        return f"{number} {two}"

    return f"{number} {many}"


def format_timedelta(delta: timedelta | None) -> str | None:
    """Возвращает время красивой строкой вида 5ч 33мин"""
    if delta is None:
        return

    total_seconds = int(delta.total_seconds())
    days, remainder = divmod(total_seconds, 3600 * 24)
    hours, remainder = divmod(remainder, 3600)
    minutes, seconds = divmod(remainder, 60)

    result: list[str] = []
    if days:
        result.append(f"{days}д" if days == 1 else f"{days}дн")
    if hours:
        result.append(f"{hours}ч")
    if minutes:
        result.append(f"{minutes}мин")
    if seconds:
        result.append(f"{seconds}сек")

    return " ".join(result[:2])


def short_name(subject: str) -> str:
    """Сокращает название предмета до первого слова."""
    return subject.split()[0]


def format_list(items: list[str], limit: int | None = 5, shorten: bool = True) -> str:
    """Форматирует список предметов: сокращает названия и обрезает до лимита."""
    if not items:
        return ""

    processed: list[str] = [short_name(s) if shorten else s for s in items]

    if limit and len(processed) > limit:
        visible: str = ", ".join(processed[:limit])
        return f"{visible} <i>и др.</i>"

    return f"{', '.join(processed)}"


def build_grades_distribution(counts: Counter[int]) -> list[str]:
    """Формирует список строк с разбивкой количества оценок по номиналам."""
    lines: list[str] = []
    for grade in (5, 4, 3, 2, 1):
        if counts[grade] > 0:
            lines.append(
                f"{GRADE_BADGES[grade]} {GRADE_LABELS[grade]}: <b>{counts[grade]}</b>"
            )
    return lines


def build_quantity_extremes(items: list[tuple[str, int]]) -> list[str]:
    """Находит и форматирует рекорды по количеству оценок (максимум и минимум)."""
    max_qty: int = max(qty for _, qty in items)
    min_qty: int = min(qty for _, qty in items)

    max_subjs: list[str] = [subj for subj, qty in items if qty == max_qty]
    formatted_max: str = format_list(max_subjs, limit=4)

    result: list[str] = [
        f"🔥 <b>Больше всего оценок ({max_qty} шт.):</b>\n{formatted_max}"
    ]

    if max_qty != min_qty:
        min_subjs: list[str] = [subj for subj, qty in items if qty == min_qty]
        formatted_min: str = format_list(min_subjs, limit=4)
        result.append(f"❄️ <b>Меньше всего оценок ({min_qty} шт.):</b>\n{formatted_min}")

    return result
