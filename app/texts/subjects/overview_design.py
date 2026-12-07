import html
from datetime import datetime

from aiosqlite import Row

from app.database.school.subjects import SubjectInfo
from app.texts.subjects.calculations import calculate_improvement_hint
from app.utils.formatters import WEEKDAYS_SHORT, pluralize

WEEKDAYS_ORDER = {"1": 0, "2": 1, "3": 2, "4": 3, "5": 4, "6": 5, "0": 6}


def format_subject_overview(subject: str, info: SubjectInfo) -> str:
    header = f"📚 <b>{html.escape(subject)}</b>"
    if info.place_in_top and info.subject_counts:
        header += f" • <b>{info.place_in_top}</b> место из <b>{info.subject_counts}</b>"

    total_lessons = info.past_lessons + info.remaining_lessons
    lesson_parts: list[str] = []
    if info.schedule:
        ordered_days = sorted(info.schedule, key=lambda d: WEEKDAYS_ORDER.get(d, 99))
        days_str = ", ".join(WEEKDAYS_SHORT.get(d, d) for d in ordered_days)
        lesson_parts.append(f"📅 <b>Дни:</b> {days_str}")

    if total_lessons > 0:
        pct = round(info.past_lessons / total_lessons * 100)
        progress = f"⏳ <b>Уроки:</b> прошло <b>{info.past_lessons}</b> из <b>{total_lessons}</b> ({pct}%)"
        if info.next_lesson:
            next_dt = datetime.fromisoformat(info.next_lesson).strftime("%d.%m")
            progress += f" • след. <b>{next_dt}</b>"
        lesson_parts.append(progress)

    blocks: list[str] = [header]
    if lesson_parts:
        blocks.append("\n".join(lesson_parts))

    blocks.append("——————————————————")

    if info.my_marks_count > 0:
        diff = info.my_wa - info.class_wa
        if info.class_marks == 0 or abs(diff) < 0.005:
            diff_str = "на уровне класса"
        elif diff > 0:
            diff_str = f"🟢 <b>+{diff:.2f}</b> к классу"
        else:
            diff_str = f"🟡 <b>{diff:.2f}</b> от класса"

        my_lines: list[str] = [
            "👤 <b>Твоя сводка</b>",
            f"• <b>Балл:</b> <code>{info.my_wa:.2f}</code> ({diff_str})",
        ]
        if info.wa_grades.my_place:
            my_lines.append(
                f"• <b>Место в классе:</b> <b>{info.wa_grades.my_place}</b> из <b>{info.wa_grades.person_counts}</b>"
            )
        my_lines.append(
            f"• <b>Оценки ({info.my_marks_count} шт.):</b> <code>{info.my_marks}</code>"
        )

        if info.last_work:
            lw = info.last_work
            lw_date = datetime.fromisoformat(lw.date).strftime("%d.%m")
            lw_title = f": {html.escape(lw.title)}" if lw.title else ""
            my_lines.append(
                f"• <b>Последняя:</b> <b>{lw.mark}</b> (×{lw.weight}) · 🗓 {lw_date} — "
                f"<i>{html.escape(lw.work_type)}{lw_title}</i>"
            )

        hint = calculate_improvement_hint(
            info.my_weighted_sum, info.my_total_weight, info.my_wa
        )
        if hint:
            my_lines.append(hint)

        blocks.append("\n".join(my_lines))
    else:
        blocks.append(
            "👤 <b>Твоя сводка</b>\nУ тебя пока нет оценок по этому предмету."
        )

    blocks.append("——————————————————")

    wa = info.wa_grades
    if info.class_marks > 0 and wa.person_counts > 0:
        avg_per_student = info.class_marks / wa.person_counts
        class_lines: list[str] = [
            "👥 <b>Статистика класса</b>",
            (
                f"• <b>Средний балл:</b> <code>{info.class_wa:.2f}</code> "
                f"(от <code>{wa.min_wa:.2f}</code> до <code>{wa.max_wa:.2f}</code>)"
            ),
        ]
        if wa.best_user_name and wa.best_user_wa is not None:
            class_lines.append(
                f"• <b>Лидер:</b> {html.escape(wa.best_user_name)} (<code>{wa.best_user_wa:.2f}</code>)"
            )

        dist_parts = [
            f"🟢 {wa.fv_counts}",
            f"🔵 {wa.fr_counts}",
            f"🟡 {wa.th_counts}",
        ]
        if wa.tw_counts > 0:
            dist_parts.append(f"🔴 {wa.tw_counts}")
        class_lines.append(f"• <b>Успеваемость (5/4/3):</b> {' • '.join(dist_parts)}")

        works_parts: list[str] = []
        if info.ctl_works > 0:
            works_parts.append(f"• <b>Контрольных</b> — {info.ctl_works}")
        if info.idp_works > 0:
            works_parts.append(f"• <b>Самостоятельных</b> — {info.idp_works}")

        works_tail = "\n" + "\n".join(works_parts) if works_parts else ""
        class_lines.append(
            f"• <b>Активность:</b> ~{avg_per_student:.1f} оц./чел. (всего <b>{info.class_marks} оценок</b>){works_tail}"
        )

        blocks.append("\n".join(class_lines))
    else:
        blocks.append("👥 <b>Статистика класса</b>\nОценок по этому предмету пока нет.")

    return "\n\n".join(blocks)


def format_subjects_leaderboard(rows: list[Row]) -> str:
    if not rows:
        return "🏆 <b>Топ предметов</b>\n\nПока нет оценок ни по одному предмету."

    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    lines: list[str] = []

    for idx, r in enumerate(rows, start=1):
        subject = html.escape(str(r["subject"]))
        wa = float(r["wa_grade"])
        marks_count = int(r["marks_count"])
        prefix = medals.get(idx, f"<b>{idx}.</b>")
        marks_label = pluralize(
            number=marks_count, one="оценка", two="оценки", many="оценок"
        )
        lines.append(
            f"{prefix} <b>{subject}</b> — <code>{wa:.2f}</code> <i>({marks_label})</i>"
        )

    total_marks = sum(int(r["marks_count"]) for r in rows)
    avg_all = sum(float(r["wa_grade"]) for r in rows) / len(rows)

    blocks: list[str] = [
        "🏆 <b>Топ предметов по успеваемости класса</b>",
        "\n".join(lines),
        "——————————————————",
        (
            f"📊 <b>Средний балл по всем предметам:</b> <code>{avg_all:.2f}</code>\n"
            f"📝 <b>Всего выставлено:</b> {pluralize(total_marks, 'оценка', 'оценки', 'оценок')}\n"
            "<i>Учитываются все оценки класса с весом работ. Предметы без оценок скрыты.</i>"
        ),
    ]

    return "\n\n".join(blocks)
