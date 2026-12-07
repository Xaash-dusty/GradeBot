import hashlib

import aiosqlite

from app.config import PASSWORD_SALT


def _calculate_stable_password(person_id: int) -> str:
    """Вычисляет всегда одинаковый пароль для конкретного person_id."""
    raw_string = f"{person_id}:{PASSWORD_SALT}"

    # Кодируем строку в байты (хэш-функции работают только с байтами)
    string_bytes = raw_string.encode("utf-8")

    # Хэшируем с помощью алгоритма SHA-256
    hash_object = hashlib.sha256(string_bytes)

    # Получаем хэш в виде строки из букв и цифр (длиной 64 символа)
    hex_digest = hash_object.hexdigest()

    return hex_digest[:8]


async def populate_person_passwords(db: aiosqlite.Connection) -> None:
    async with db.execute("""
        SELECT p.person_id FROM persons AS p
            LEFT JOIN person_passwords AS pp ON pp.person_id = p.person_id
        WHERE pp.person_id IS NULL
    """) as cursor:
        rows = await cursor.fetchall()

    if not rows:
        return

    # Получаем person_id тех, кому нужен пароль
    person_ids = [row["person_id"] for row in rows]

    data = []
    for p_id in person_ids:
        password = _calculate_stable_password(p_id)
        data.append((p_id, password))

    await db.executemany(
        "INSERT INTO person_passwords (person_id, password) VALUES (?, ?)", data
    )
    await db.commit()
