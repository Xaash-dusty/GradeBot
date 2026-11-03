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
