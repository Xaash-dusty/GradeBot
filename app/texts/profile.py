import html
from datetime import datetime, timedelta, timezone

from app.utils.formatters import format_timedelta

MSK_TZ = timezone(timedelta(hours=3))

ROLE_INFO: dict[str, tuple[str, str]] = {
    "admin": ("Администратор", "Полный доступ ко всему возможному."),
    "moder": ("Модератор", "Имеет доступ к данным пользователя и к управлению."),
    "user": ("Ученик", "Доступны базовые функции а также оценки других пользователей."),
    "guest": ("Гость", "Доступны лишь базовые функции бота."),
}


def get_profile_text(
    remaining_time: timedelta | None,
    is_anon: bool,
    name: str,
    reg_date_str: str,
    role: str,
) -> str:
    role_name, role_description = ROLE_INFO.get(
        role, ("Гость", "Доступны лишь базовые функции бота.")
    )
    safe_name = html.escape(name)

    if is_anon:
        anonymity_text = (
            "Статус: <b>включена</b>\n"
            "В оценках класса вместо твоего имени будет отображаться «Аноним».\n"
            "Чтобы показать имя, нажми кнопку ниже или используй /deanon."
        )
        anonymity_action = "выключить"
    else:
        anonymity_text = (
            "Статус: <b>выключена</b>\n"
            "В оценках класса отображается твоё имя.\n"
            "Чтобы скрыть его, нажми кнопку ниже или используй /anon."
        )
        anonymity_action = "включить"

    remaining_time_str = format_timedelta(remaining_time)
    if remaining_time_str:
        change_text = (
            f"Снова {anonymity_action} анонимность можно через "
            f"<b>{remaining_time_str}</b>."
        )
    else:
        change_text = "Сейчас ты можешь изменить анонимность."

    reg_date = datetime.fromisoformat(reg_date_str)
    if reg_date.tzinfo is None:
        reg_date = reg_date.replace(tzinfo=MSK_TZ)
    else:
        reg_date = reg_date.astimezone(MSK_TZ)

    account_age = max(datetime.now(tz=MSK_TZ) - reg_date, timedelta())
    account_age_str = format_timedelta(account_age) or "меньше минуты"

    return (
        "<b>Твой профиль</b>\n\n"
        "👤 <b>Аккаунт</b>\n"
        f"Имя в оценках: <b>{safe_name}</b>\n"
        f"Роль: <b>{role_name}</b>\n"
        f"<i>{role_description}</i>\n\n"
        "🔒 <b>Анонимность</b>\n"
        f"{anonymity_text}\n"
        "Менять её можно раз в 24 часа. "
        f"{change_text}\n\n"
        "📊 <b>Оценки класса</b>\n"
        "При сравнении с классом учитываются оценки всех учеников с учётом "
        "веса работ, даже если они не подключили аккаунт к боту. "
        "Просматривать оценки учеников по отдельности можно только у тех, "
        "кто подключил аккаунт.\n\n"
        "📅 <b>Аккаунт в боте</b>\n"
        f"Создан: <b>{reg_date:%d.%m.%Y в %H:%M}</b>\n"
        f"Возраст: <b>{account_age_str}</b>"
    )
