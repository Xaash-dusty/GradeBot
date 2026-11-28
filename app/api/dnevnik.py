# from datetime import date, timedelta

import aiohttp

from app.config import GROUP, SCHOOL


async def get_persons(
    session: aiohttp.ClientSession,
) -> list[tuple[int, int, str, str]]:
    url = f"edu-groups/{GROUP}/persons"

    async with session.get(url) as response:
        persons = await response.json()

    return [(p["id"], p["userId"], p["shortName"], p["sex"]) for p in persons]


async def get_subjects(session: aiohttp.ClientSession) -> list[tuple[int, str]]:
    url = f"edu-groups/{GROUP}/subjects"

    async with session.get(url) as response:
        subjects = await response.json()

    return [(s["id"], s["name"]) for s in subjects]


async def get_lessons_and_works(
    session: aiohttp.ClientSession,
) -> tuple[list[tuple[int, int, str, str]], list[tuple[int, int, int]]]:
    date_from = "2026-11-02"
    # today = date.today()
    # date_to = str(today + timedelta(days=14))
    date_to = "2026-12-31"
    url = f"edu-groups/{GROUP}/lessons/{date_from}/{date_to}"

    async with session.get(url) as response:
        row_lessons = await response.json()

    works = [
        (w["id"], w["lesson"], w["workType"]) for l in row_lessons for w in l["works"]
    ]
    lessons = [
        (l["id"], l["subject"]["id"], l["title"], l["date"]) for l in row_lessons
    ]

    return (lessons, works)


async def get_work_types(
    session: aiohttp.ClientSession,
) -> list[tuple[int, str, str, int]]:
    url = f"work-types/{SCHOOL}"

    async with session.get(url) as response:
        work_types = await response.json()

    return [
        (w_t["id"], w_t["kind"], w_t["title"], int(w_t["weight"]))
        for w_t in work_types
        if "weight" in w_t
    ]


async def get_marks(session: aiohttp.ClientSession) -> list[tuple[int, int, int, int]]:
    date_from = "2026-11-02"
    # today = date.today()
    # date_to = str(today + timedelta(days=14))
    date_to = "2026-12-31"
    url = f"edu-groups/{GROUP}/marks/{date_from}/{date_to}"

    async with session.get(url) as response:
        marks = await response.json()

    return [(m["id"], m["person"], m["work"], int(m["value"][0])) for m in marks]
