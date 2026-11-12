from datetime import datetime, timedelta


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


def get_role_info(role: str) -> str | None:
    match role:
        case "admin":
            return "Это самая высокая роль. С ней у тебя полный доступ ко всем функциям бота"
        case "moder":
            return "Это 2-ая по важности роль. Она дает множество возможностей, таких как бан или список пользователей"
        case "user":
            return (
                "Это 3-я роль. Она открывает доступ к отзывам и оценкам других учеников"
            )
        case "guest":
            return (
                "Это вступительная роль. Она дает доступ только к базовым функциям бота"
            )
        case "_":
            pass


def get_profile_text(
    remaining_time: timedelta | None,
    is_anon: bool,
    name: str,
    reg_date_str: str,
    role: str,
) -> str:
    result: list[str] = ["<b>Профиль</b>"]

    result.append(
        f"Имя — <b>{f'<tg-spoiler>{name}</tg-spoiler>' if is_anon else name}</b>. \n"
        "Это имя видят другие пользователи в оценках класса если у тебя <i>выключена</i> анонимность"
    )

    result.append(
        "Анонимность <b>включена</b>, это значит что другие пользователи будут видеть <i>'Аноним'</i> вместо твоего имени\n"
        "Чтобы выключить анонимность, введи команду /deanon или воспользуйся клавиатурой ниже"
        if is_anon
        else "Анонимность <b>выключена</b>, это значит что другие пользователи будут видеть твое имя\n"
        "Чтобы включить анонимность, введи команду /anon или воспользуйся клавиатурой ниже"
    )

    result.append("‼ Возможность смены анонимности доступна раз в 24 часа")

    remaining_time_str: str | None = format_timedelta(remaining_time)
    result.append(
        f"Ты уже менял анонимность недавно. Возможность снова <i>{'выключить' if is_anon else 'включить'}</i> ее "
        f"будет доступна через <b>{remaining_time_str}</b>"
        if remaining_time_str
        else "Ты можешь сменить анонимность прямо <i>сейчас</i>"
    )

    result.append(
        "В расчетах средних баллов по классу учитывается каждый ученик, даже тот, кто не зарегистрирован в боте\n"
        "<u>Однако</u> оценки конкретных учеников ты можешь увидеть только если ученик зарегистрирован в боте"
    )

    result.append(f"Роль — <b>{role}</b>. {get_role_info(role)}")

    reg_time_left: timedelta = datetime.now() - datetime.fromisoformat(reg_date_str)
    reg_time_left_str = format_timedelta(reg_time_left)
    result.append(
        f"Дата создания аккаунта: {reg_date_str}\nТвоему аккаунту {reg_time_left_str}"
    )

    return "\n\n".join(result)
