import asyncio
import logging
import time

import aiohttp
from aiosqlite import Connection

from app.api.dnevnik import (
    get_lessons_and_works,
    get_marks,
    get_persons,
    get_subjects,
    get_work_types,
)
from app.config import DNEVNIK_API_TOKEN
from app.database.school.update import (
    update_lessons,
    update_marks,
    update_persons,
    update_subjects,
    update_work_types,
    update_works,
)

logger = logging.getLogger(__name__)

if DNEVNIK_API_TOKEN is None:
    logger.error("DNEVNIK_API_TOKEN is not set")
    raise RuntimeError("DNEVNIK_API_TOKEN is not found")

HEADERS = {"Access-Token": DNEVNIK_API_TOKEN}


async def auto_update_db(db: Connection) -> None:
    """Automatic update of all tables"""
    try:
        start = time.perf_counter()

        async with aiohttp.ClientSession(
            base_url="https://api.dnevnik.ru/v2.0/",
            headers=HEADERS,
            raise_for_status=True,
        ) as session:
            # Получаем работы из уроков, т.к. специального эндпоинта для получения всех работ нет
            new_data = await asyncio.gather(
                get_marks(session=session),
                get_persons(session=session),
                get_subjects(session=session),
                get_work_types(session=session),
                get_lessons_and_works(session=session),
            )

        marks, persons, subjects, work_types, lessons_and_works = new_data

        # Порядок важен, т.к. могут сломаться внешние ключи
        await update_persons(db=db, persons=persons)
        await update_subjects(db=db, subjects=subjects)
        await update_lessons(db=db, lessons=lessons_and_works[0])
        await update_work_types(db=db, work_types=work_types)
        await update_works(db=db, works=lessons_and_works[1])
        await update_marks(db=db, marks=marks)

    except aiohttp.ClientResponseError as e:
        logger.exception(
            f"API вернул HTTP-ошибку {e.status} по url {e.request_info.url}"
        )

    except (TimeoutError, aiohttp.ClientError, aiohttp.ClientConnectionError):
        logger.exception("Ошибка соединения с API")

    except (TypeError, ValueError, KeyError):
        logger.exception("Некорректные данные от API")

    except Exception:
        logger.exception("Неожиданная ошибка при обновлении БД")

    else:
        logger.info(
            f"Database was updated. The update took {time.perf_counter() - start:.2f}s"
        )


async def periodic_update(db: Connection, interval: int) -> None:
    while True:
        await auto_update_db(db=db)
        await asyncio.sleep(interval)