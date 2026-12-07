import math

from app.utils.formatters import pluralize


def _calculate_score(
    weighted_sum: float, total_weight: float, grade: int, count: int
) -> float:
    """Высчитывает новый средний балл при добавлении `count` оценок номиналом `grade` (весом 1)."""
    return round((weighted_sum + grade * count) / (total_weight + count), 2)


def _needed_grades(
    weighted_sum: float, total_weight: float, target_score: float, grade: int
) -> int:
    """
    Рассчитывает минимальное количество оценок `grade` (весом 1) для достижения `target_score`.

    Вывод формулы:
    (weighted_sum + grade * n) / (total_weight + n) >= target_score
    weighted_sum + grade * n >= target_score * total_weight + target_score * n
    n * (grade - target_score) >= target_score * total_weight - weighted_sum
    n >= (target_score * total_weight - weighted_sum) / (grade - target_score)
    """
    if grade <= target_score:
        return 0
    needed = (target_score * total_weight - weighted_sum) / (grade - target_score)
    return max(0, math.ceil(needed))


def calculate_improvement_hint(
    weighted_sum: float, total_weight: float, current_wa: float
) -> str:
    """Рассчитывает, какие оценки нужны для повышения балла или какой есть запас прочности."""
    if total_weight <= 0:
        return ""

    # 1. СЦЕНАРИЙ «ОТЛИЧНИК» (балл >= 4.50): считаем запас прочности до падения ниже 4.50
    if current_wa >= 4.5:
        # Вывод формулы запаса четвёрок (весом 1):
        # (weighted_sum + 4 * n) / (total_weight + n) >= 4.5
        # n * (4.5 - 4) <= weighted_sum - 4.5 * total_weight  =>  n <= (weighted_sum - 4.5 * total_weight) / 0.5
        safe_fours: int = math.floor((weighted_sum - 4.5 * total_weight) / 0.5)

        if safe_fours > 0:
            safe_score: float = _calculate_score(
                weighted_sum, total_weight, 4, safe_fours
            )
            fours_text: str = pluralize(safe_fours, "четвёрку", "четвёрки", "четвёрок")
            return (
                f"🛡 <b>Отличный запас!</b> Можно получить ещё <b>{fours_text}</b> — "
                f"пятёрка сохранится (балл станет <i>{safe_score}</i>)."
            )

        fallen_score: float = _calculate_score(weighted_sum, total_weight, 4, 1)
        return (
            f"⚠️ <b>На грани!</b> Даже одна четвёрка опустит средний балл "
            f"до <i>{fallen_score}</i> (ниже пятёрки)."
        )

    # 2. ОПРЕДЕЛЯЕМ БЛИЖАЙШУЮ ЦЕЛЬ
    # Формат: (порог_балла, целевая_оценка, целевая_оценка_словом, словарь_склонений_для_целевой_оценки)
    if current_wa < 2.5:
        target_score, target_grade = 2.5, 3
        forms = ("тройку", "тройки", "троек")
    elif current_wa < 3.5:
        target_score, target_grade = 3.5, 4
        forms = ("четвёрку", "четвёрки", "четвёрок")
    else:
        target_score, target_grade = 4.5, 5
        forms = ("пятёрку", "пятёрки", "пятёрок")

    # 3. СЧИТАЕМ КОЛИЧЕСТВО ЦЕЛЕВЫХ ОЦЕНОК (например, четвёрок для выхода на «4»)
    needed_target: int = _needed_grades(
        weighted_sum, total_weight, target_score, target_grade
    )
    if needed_target <= 0:
        return ""

    future_target_score: float = _calculate_score(
        weighted_sum, total_weight, target_grade, needed_target
    )
    target_text: str = pluralize(needed_target, *forms)

    hint: str = (
        f"🎯 До «<b>{target_grade}</b>» в четверти нужно получить "
        f"<b>{target_text}</b> (балл станет <i>{future_target_score}</i>)."
    )

    # 4. ЕСЛИ ЦЕЛЬ НИЖЕ ПЯТЁРКИ — ПОКАЗЫВАЕМ БЫСТРЫЙ СПОСОБ ЧЕРЕЗ ПЯТЁРКИ (если он реально быстрее)
    if target_grade < 5:
        needed_fives: int = _needed_grades(weighted_sum, total_weight, target_score, 5)
        if 0 < needed_fives < needed_target:
            future_fives_score: float = _calculate_score(
                weighted_sum, total_weight, 5, needed_fives
            )
            fives_text: str = pluralize(needed_fives, "пятёрку", "пятёрки", "пятёрок")
            hint += f"\n⚡ Быстрее: <b>{fives_text}</b> (балл станет <i>{future_fives_score}</i>)."

    return hint
