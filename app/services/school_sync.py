import asyncio
import logging
import time

import aiohttp
from aiogram import Bot
from aiosqlite import Connection

from app.api.dnevnik import (
    get_coursework,
    get_marks,
    get_person_groups,
    get_persons,
    get_subjects,
    get_work_types,
)
from app.config import ADMIN_ID, ADMIN_PERSON, DNEVNIK_API_TOKEN
from app.database.school.update import (
    UpdateMarksResult,
    update_homeworks,
    update_lessons,
    update_marks,
    update_person_groups,
    update_persons,
    update_subjects,
    update_work_types,
    update_works,
)
from app.notifications import deleted_mark_notify, new_mark_notify, notify_admin
from app.services.pwd_population import populate_person_passwords

logger = logging.getLogger(__name__)

if DNEVNIK_API_TOKEN is None:
    logger.error("DNEVNIK_API_TOKEN is not set")
    raise RuntimeError("DNEVNIK_API_TOKEN is not found")

HEADERS = {"Access-Token": DNEVNIK_API_TOKEN}


async def update_db(
    db: Connection, bot: Bot | None = None, silent: bool = False
) -> tuple[bool, float]:
    """Automatic update of all tables"""
    start = time.perf_counter()
    try:
        async with aiohttp.ClientSession(
            base_url="https://api.dnevnik.ru/v2.0/",
            headers=HEADERS,
            raise_for_status=True,
        ) as session:
            # Получаем работы из уроков, т.к. специального эндпоинта для получения всех работ нет
            new_data = await asyncio.gather(
                get_marks(session=session),
                get_persons(session=session),
                get_person_groups(session=session),
                get_subjects(session=session),
                get_work_types(session=session),
                get_coursework(session=session),
            )

        marks, persons, person_groups, subjects, work_types, lessons_and_works = (
            new_data
        )

        # Порядок важен, т.к. иначе могут сломаться внешние ключи
        await update_persons(db=db, persons=persons)
        await update_person_groups(db=db, person_groups=person_groups)
        await update_subjects(db=db, subjects=subjects)
        await update_lessons(db=db, lessons=lessons_and_works[0])
        await update_work_types(db=db, work_types=work_types)
        await update_works(db=db, works=lessons_and_works[1])
        await update_homeworks(db=db, homeworks=lessons_and_works[2])

        await populate_person_passwords(db=db)
        await db.execute(
            "INSERT OR IGNORE INTO user_accounts (telegram_id, person_id) VALUES (?, ?)",
            (ADMIN_ID, ADMIN_PERSON),
        )
        await db.execute("INSERT OR IGNORE INTO user_anon (telegram_id) VALUES (?)", (ADMIN_ID,))

        marks_result: UpdateMarksResult = await update_marks(db=db, marks=marks)
        if marks_result.is_aborted:
            logger.warning(
                "API вернул пустой список оценок, обновление marks пропущено"
            )
            if bot is not None:
                await notify_admin(
                    bot=bot,
                    text="API Дневника вернул пустой список оценок. Массовое удаление предотвращено.",
                )
        elif not silent:
            for mark_info in marks_result.deleted:
                await deleted_mark_notify(bot=bot, mark=mark_info)

            for mark_info in marks_result.upserted:
                await new_mark_notify(bot=bot, mark=mark_info)

    except aiohttp.ClientResponseError as e:
        elapsed = time.perf_counter() - start
        logger.exception(
            f"API вернул HTTP-ошибку {e.status} по url {e.request_info.url}"
        )
        return False, elapsed

    except (TimeoutError, aiohttp.ClientError, aiohttp.ClientConnectionError) as e:
        elapsed = time.perf_counter() - start
        logger.warning(f"Ошибка соединения с API: {e}")
        return False, elapsed

    except (TypeError, ValueError, KeyError):
        elapsed = time.perf_counter() - start
        logger.exception("Некорректные данные от API")
        return False, elapsed

    except Exception:
        elapsed = time.perf_counter() - start
        logger.exception("Неожиданная ошибка при обновлении БД")
        return False, elapsed

    elapsed = time.perf_counter() - start
    logger.debug(f"Database was updated. The update took {elapsed:.2f}s")
    return True, elapsed


async def periodic_update(
    db: Connection, interval: int, bot: Bot | None = None
) -> None:
    success_count = error_count = 0
    total_time = 0.0
    last_report_time = time.monotonic()

    # Первичная тихая синхронизация с паузой при сбоях
    while True:
        is_start_ok, _ = await update_db(db=db, bot=bot, silent=True)
        if is_start_ok:
            break
        logger.warning(f"Первичная синхронизация не удалась, повтор через {10}с...")
        await asyncio.sleep(10)

    await asyncio.sleep(interval)

    while True:
        is_ok, elapsed = await update_db(db=db, bot=bot)

        if is_ok:
            success_count += 1
            total_time += elapsed
        else:
            error_count += 1

        now = time.monotonic()
        if now - last_report_time >= 3600:
            avg_time = (total_time / success_count) if success_count > 0 else 0.0
            logger.info(
                f"Сводка синхронизации БД за час: успешно — {success_count}, "
                f"ошибок — {error_count}, среднее время — {avg_time:.2f}s"
            )
            success_count = 0
            error_count = 0
            total_time = 0.0
            last_report_time = now

        await asyncio.sleep(interval)
