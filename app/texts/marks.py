from aiosqlite import Row


def get_total_marks(rows: list[Row], totals: list[int | None]) -> list[str]:
    subject_len: int = max(len(row["subject"]) for row in rows)
    lines: list[str] = [
        f"{'Предмет':<{subject_len}} | {'Ср':<12} | {'Взвеш':<7} | Итог"
    ]
    for r, total in zip(rows, totals):
        sub_str = f"{r['subject']:<{subject_len}}"
        avg_str = f"{r['avg_score']:.2f}" if total else "Нет оценок"
        wa_str = f"{r['wa_score']:.2f}" if total else "—"

        lines.append(
            f"{sub_str} | {avg_str:<12} | {wa_str:<7} | {total if total else '—'}"
        )
    return lines


def get_count_marks(marks: list[int]) -> list[str]:
    fives, fours, threes, twos, ones = (
        marks.count(5),
        marks.count(4),
        marks.count(3),
        marks.count(2),
        marks.count(1),
    )
    result: list[str] = [f"<b>Всего — {fives + fours + threes + twos + ones}</b>"]
    if fives:
        result.append(f"Пятерок — {fives}")
    if fours:
        result.append(f"Четверок — {fours}")
    if threes:
        result.append(f"Троек — {threes}")
    if twos:
        result.append(f"Двоек — {twos}")
    if ones:
        result.append(f"Единиц — {ones}")
    return result
