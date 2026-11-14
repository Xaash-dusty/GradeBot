from datetime import timedelta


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
