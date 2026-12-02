import logging

from aiohttp import ClientSession

from app.config import GROUP, SCHOOL

logger = logging.getLogger(__name__)


# TODO Добавить аннотации типов к получаемым данным чтобы понимать в каком ивде приходит результат
async def get_persons(
    session: ClientSession,
) -> list[tuple[int, int, str, str]]:
    url = f"edu-groups/{GROUP}/persons"

    async with session.get(url) as response:
        persons = await response.json()

    return [(p["id"], p["userId"], p["shortName"], p["sex"]) for p in persons]


async def _get_group_ids(session: ClientSession) -> list[int]:
    groups_url = f"edu-groups/{GROUP}/parallel"

    async with session.get(groups_url) as response:
        groups: list[dict] = await response.json()

    return [g["id"] for g in groups if g["id"] == GROUP or GROUP in g["parentIds"]]


async def _get_person_groups(
    session: ClientSession, group_ids: list[int]
) -> list[dict]:
    person_groups_url = "edu-groups/students"

    async with session.post(person_groups_url, json=group_ids) as response:
        person_groups: list[dict] = await response.json()

    return person_groups


async def get_person_groups(session: ClientSession) -> list[tuple[int, int]]:
    group_ids: list[int] = await _get_group_ids(session)
    person_groups: list[dict] = await _get_person_groups(session, group_ids)

    result: list[tuple[int, int]] = []
    for group in person_groups:
        for student in group["students"]:
            if student["membershipstatus"] == "Active":
                result.append((group["group"]["id"], student["person"]["id"]))

    return result


async def get_subjects(session: ClientSession) -> list[tuple[int, str]]:
    url = f"edu-groups/{GROUP}/subjects"

    async with session.get(url) as response:
        subjects = await response.json()

    return [(s["id"], s["name"]) for s in subjects]


async def get_coursework(
    session: ClientSession,
) -> tuple[
    list[tuple[int, int, int, str, str]],
    list[tuple[int, int, int]],
    list[tuple[int, str]],
]:
    date_from = "2026-11-02"
    date_to = "2026-12-31"
    url = f"edu-groups/{GROUP}/lessons/{date_from}/{date_to}"

    async with session.get(url) as response:
        row_lessons = await response.json()

    works = [
        (w["id"], w["lesson"], w["workType"]) for l in row_lessons for w in l["works"]
    ]
    homeworks = [
        (w["id"], w["text"])
        for l in row_lessons
        for w in l["works"]
        if w["type"] == "Homework"
    ]
    lessons = [
        (l["id"], l["subject"]["id"], l["group"], l["title"], l["date"])
        for l in row_lessons
    ]

    return (lessons, works, homeworks)


async def get_work_types(
    session: ClientSession,
) -> list[tuple[int, str, str, int]]:
    url = f"work-types/{SCHOOL}"

    async with session.get(url) as response:
        work_types = await response.json()

    return [
        (w_t["id"], w_t["kind"], w_t["title"], int(w_t["weight"]))
        for w_t in work_types
        if "weight" in w_t
    ]


async def get_marks(session: ClientSession) -> list[tuple[int, int, int, int]]:
    date_from = "2026-11-02"
    date_to = "2026-12-31"
    url = f"edu-groups/{GROUP}/marks/{date_from}/{date_to}"

    async with session.get(url) as response:
        marks = await response.json()

    return [(m["id"], m["person"], m["work"], int(m["value"][0])) for m in marks]
