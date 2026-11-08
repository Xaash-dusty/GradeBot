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
    elapsed_time: timedelta | None, is_anon: bool, name: str, date_str: str, role: str
) -> str:
    result: list[str] = ["<b>Профиль</b>"]

    result.append(
        f"Имя — {name}. Это имя видят другие пользователи в оценках класса если у тебя отключена анонимность"
    )
    result.append(
        "Анонимность включена, это значит что другие пользователи будут видеть 'Аноним' вместо твоего имени\n"
        "Чтобы отключить анонимность, введи команду /deanon или воспользуйся клавиатурой ниже"
        if is_anon
        else "Анонимность отключена, это значит что другие пользователи будут видеть твое имя\n"
        "Чтобы включить анонимность, введи команду /anon или воспользуйся клавиатурой ниже"
    )

    if elapsed_time is not None and elapsed_time < timedelta(days=1):
        time_left: timedelta = timedelta(days=1) - elapsed_time
        seconds = int(time_left.total_seconds())
        hours, remainder = divmod(seconds, 3600)
        minutes, _ = divmod(remainder, 60)

        result.append(
            f"Ты уже менял анонимность недавно. Возможность снова {'отключить' if is_anon else 'включить'} ее "
            f"будет доступна через {hours}ч {minutes}мин"
        )

    result.append(
        "В расчетах средних баллов по классу принимает каждый ученик, даже тот, кто не зарегистрирован в боте"
    )
    result.append(f"Роль — {role}. {get_role_info(role)}")

    time_left = datetime.now() - datetime.fromisoformat(date_str)

    total_seconds = int(time_left.total_seconds())
    hours, remainder = divmod(total_seconds, 3600)
    minutes, _ = divmod(remainder, 60)
    days, hours = divmod(hours, 24)

    total_date_str = (
        f"{f'{days}д. ' if days else ''}{f'{hours}ч. ' if hours else ''}{minutes}мин"
    )
    result.append(
        f"Дата создания аккаунта: {date_str}\nС момента регистрации прошло {total_date_str}"
    )

    return "\n\n".join(result)
