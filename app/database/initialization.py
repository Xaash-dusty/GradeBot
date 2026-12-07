import logging

import aiosqlite

from app.config import ADMIN_ID, PASSWORD_SALT
from app.services.pwd_population import populate_person_passwords

logger = logging.getLogger(__name__)

if PASSWORD_SALT is None:
    logger.critical("The PASSWORD_SALT is not set")
    raise RuntimeError("The PASSWORD_SALT is not found")


async def init_db(db: aiosqlite.Connection) -> None:
    create_tables_query = """
    CREATE TABLE IF NOT EXISTS persons (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        person_id INTEGER NOT NULL UNIQUE,
        user_id INTEGER NOT NULL UNIQUE,
        sex TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS person_groups (
        id INTEGER PRIMARY KEY,
        group_id INTEGER NOT NULL,
        person_id INTEGER NOT NULL,
        UNIQUE (person_id, group_id),
        FOREIGN KEY (person_id) REFERENCES persons (person_id)
            ON DELETE CASCADE
            ON UPDATE CASCADE
    );
    
    CREATE TABLE IF NOT EXISTS subjects (
        id INTEGER PRIMARY KEY,
        subject_id INTEGER NOT NULL UNIQUE,
        name TEXT NOT NULL UNIQUE
    );
    
    CREATE TABLE IF NOT EXISTS lessons (
        id INTEGER PRIMARY KEY,
        lesson_id INTEGER NOT NULL UNIQUE,
        subject_id INTEGER NOT NULL,
        group_id INTEGER NOT NULL,
        title TEXT,
        date TEXT,
        FOREIGN KEY (subject_id) REFERENCES subjects (subject_id)
            ON DELETE CASCADE
            ON UPDATE CASCADE
    );

    CREATE TABLE IF NOT EXISTS work_types (
        id INTEGER PRIMARY KEY,
        work_type_id INTEGER NOT NULL UNIQUE,
        kind TEXT NOT NULL,
        title TEXT NOT NULL,
        weight INTEGER NOT NULL
    );

    CREATE TABLE IF NOT EXISTS works (
        id INTEGER PRIMARY KEY,
        work_id INTEGER NOT NULL UNIQUE,
        lesson_id INTEGER NOT NULL,
        type_id INTEGER NOT NULL,
        FOREIGN KEY (lesson_id) REFERENCES lessons (lesson_id)
            ON DELETE CASCADE
            ON UPDATE CASCADE,
        FOREIGN KEY (type_id) REFERENCES work_types (work_type_id)
            ON DELETE CASCADE
            ON UPDATE CASCADE
    );

    CREATE TABLE IF NOT EXISTS homeworks (
        id INTEGER PRIMARY KEY,
        work_id INTEGER NOT NULL UNIQUE,
        content TEXT NOT NULL DEFAULT '',
        FOREIGN KEY (work_id) REFERENCES works (work_id)
            ON DELETE CASCADE
            ON UPDATE CASCADE
    );

    CREATE TABLE IF NOT EXISTS marks (
        id INTEGER PRIMARY KEY,
        mark_id INTEGER NOT NULL UNIQUE,
        person_id INTEGER NOT NULL,
        work_id INTEGER NOT NULL,
        value INTEGER NOT NULL,
        FOREIGN KEY (person_id) REFERENCES persons (person_id)
            ON DELETE CASCADE
            ON UPDATE CASCADE,
        FOREIGN KEY (work_id) REFERENCES works (work_id)
            ON DELETE CASCADE
            ON UPDATE CASCADE
    );

    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        telegram_id INTEGER NOT NULL UNIQUE,
        username TEXT UNIQUE,
        first_name TEXT NOT NULL,
        registration_date TEXT NOT NULL DEFAULT (datetime('now', '+3 hours')),
        last_activity TEXT NOT NULL DEFAULT (datetime('now', '+3 hours'))
    );

    CREATE TABLE IF NOT EXISTS user_accounts (
        id INTEGER PRIMARY KEY,
        telegram_id INTEGER NOT NULL UNIQUE,
        person_id INTEGER NOT NULL UNIQUE,
        creation_date TEXT NOT NULL DEFAULT (datetime('now', '+3 hours')),
        FOREIGN KEY (telegram_id) REFERENCES users (telegram_id)
            ON DELETE CASCADE
            ON UPDATE CASCADE,
        FOREIGN KEY (person_id) REFERENCES persons (person_id)
            ON DELETE CASCADE
            ON UPDATE CASCADE
    );

    CREATE TABLE IF NOT EXISTS user_anon (
        id INTEGER PRIMARY KEY,
        telegram_id INTEGER NOT NULL UNIQUE,
        is_anon INTEGER NOT NULL DEFAULT 0,
        last_change_time TEXT,
        FOREIGN KEY (telegram_id) REFERENCES user_accounts (telegram_id)
            ON DELETE CASCADE
            ON UPDATE CASCADE
    );

    CREATE TABLE IF NOT EXISTS person_passwords (
        id INTEGER PRIMARY KEY,
        person_id INTEGER NOT NULL UNIQUE,
        password TEXT NOT NULL UNIQUE,
        FOREIGN KEY (person_id) REFERENCES persons (person_id)
            ON DELETE CASCADE
            ON UPDATE CASCADE
    );

    CREATE TABLE IF NOT EXISTS roles (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL UNIQUE
    );

    CREATE TABLE IF NOT EXISTS user_roles (
        id INTEGER PRIMARY KEY,
        telegram_id INTEGER NOT NULL UNIQUE,
        role_id INTEGER NOT NULL DEFAULT 4,
        FOREIGN KEY (telegram_id) REFERENCES users (telegram_id)
            ON DELETE CASCADE
            ON UPDATE CASCADE,
        FOREIGN KEY (role_id) REFERENCES roles (id)
            ON DELETE SET DEFAULT
            ON UPDATE CASCADE
    );

    CREATE TABLE IF NOT EXISTS bans (
        id INTEGER PRIMARY KEY,
        telegram_id INTEGER NOT NULL UNIQUE,
        cause TEXT NOT NULL DEFAULT 'Админ так решил.',
        ban_date TEXT NOT NULL DEFAULT (datetime('now', '+3 hours')),
        FOREIGN KEY (telegram_id) REFERENCES users (telegram_id)
            ON DELETE CASCADE
            ON UPDATE CASCADE
    );

    CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY,
        telegram_id INTEGER,
        content TEXT NOT NULL,
        date TEXT NOT NULL DEFAULT (datetime('now', '+3 hours')),
        UNIQUE (telegram_id, content),
        FOREIGN KEY (telegram_id) REFERENCES users (telegram_id)
            ON DELETE SET NULL
            ON UPDATE CASCADE
    );
    """

    await db.executescript(create_tables_query)

    roles_data = [("admin",), ("moder",), ("user",), ("guest",)]
    await db.executemany("INSERT OR IGNORE INTO roles (name) VALUES (?)", roles_data)
    await db.execute("INSERT OR IGNORE INTO users (telegram_id, first_name) VALUES (?, ?)", (ADMIN_ID, ""))
    await db.execute("INSERT OR IGNORE INTO user_roles (telegram_id, role_id) VALUES (?, ?)", (ADMIN_ID, 1))

    await populate_person_passwords(db=db)

    await db.commit()

    logger.info("Database has been initialized")
