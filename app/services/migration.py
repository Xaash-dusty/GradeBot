import logging

from aiosqlite import Connection

logger = logging.getLogger(__name__)


async def run_migrations(db: Connection):
    async with db.execute("PRAGMA user_version") as cursor:
        row = await cursor.fetchone()
        current_version = row[0]

    if current_version < 1:
        logger.debug(f"Текущая версия БД — {current_version}")
        logger.debug("Запуск миграции БД до версии 1...")
        await db.executescript("""
            PRAGMA foreign_keys=off;
            BEGIN TRANSACTION;

            -- 1. Таблица users
            CREATE TABLE users_new (
                id INTEGER PRIMARY KEY,
                telegram_id INTEGER NOT NULL UNIQUE,
                username TEXT UNIQUE,
                first_name TEXT NOT NULL,
                registration_date TEXT NOT NULL DEFAULT (datetime('now', '+3 hours')),
                last_activity TEXT NOT NULL DEFAULT (datetime('now', '+3 hours'))
            );
            INSERT INTO users_new (id, telegram_id, username, first_name, registration_date, last_activity)
            SELECT 
                id, 
                telegram_id, 
                username, 
                first_name, 
                datetime(registration_date, '+3 hours'), 
                datetime(last_activity, '+3 hours') 
            FROM users;
            DROP TABLE users;
            ALTER TABLE users_new RENAME TO users;

            -- 2. Таблица user_accounts
            CREATE TABLE user_accounts_new (
                id INTEGER PRIMARY KEY,
                telegram_id INTEGER NOT NULL UNIQUE,
                person_id INTEGER NOT NULL UNIQUE,
                creation_date TEXT NOT NULL DEFAULT (datetime('now', '+3 hours')),
                FOREIGN KEY (telegram_id) REFERENCES users (telegram_id)
                    ON DELETE CASCADE ON UPDATE CASCADE,
                FOREIGN KEY (person_id) REFERENCES persons (person_id)
                    ON DELETE CASCADE ON UPDATE CASCADE
            );
            INSERT INTO user_accounts_new (id, telegram_id, person_id, creation_date)
            SELECT id, telegram_id, person_id, datetime(creation_date, '+3 hours') 
            FROM user_accounts;
            DROP TABLE user_accounts;
            ALTER TABLE user_accounts_new RENAME TO user_accounts;

            -- 3. Таблица bans
            CREATE TABLE bans_new (
                id INTEGER PRIMARY KEY,
                telegram_id INTEGER NOT NULL UNIQUE,
                cause TEXT NOT NULL DEFAULT 'Админ так решил.',
                ban_date TEXT NOT NULL DEFAULT (datetime('now', '+3 hours')),
                FOREIGN KEY (telegram_id) REFERENCES users (telegram_id)
                    ON DELETE CASCADE ON UPDATE CASCADE
            );
            INSERT INTO bans_new (id, telegram_id, cause, ban_date)
            SELECT id, telegram_id, cause, datetime(ban_date, '+3 hours') 
            FROM bans;
            DROP TABLE bans;
            ALTER TABLE bans_new RENAME TO bans;

            -- 4. Таблица comments
            CREATE TABLE comments_new (
                id INTEGER PRIMARY KEY,
                telegram_id INTEGER,
                content TEXT NOT NULL,
                date TEXT NOT NULL DEFAULT (datetime('now', '+3 hours')),
                UNIQUE (telegram_id, content),
                FOREIGN KEY (telegram_id) REFERENCES users (telegram_id)
                    ON DELETE SET NULL ON UPDATE CASCADE
            );
            INSERT INTO comments_new (id, telegram_id, content, date)
            SELECT id, telegram_id, content, datetime(date, '+3 hours') 
            FROM comments;
            DROP TABLE comments;
            ALTER TABLE comments_new RENAME TO comments;

            -- Помечаем, что миграция №1 выполнена
            PRAGMA user_version = 1;

            COMMIT;
            PRAGMA foreign_keys=on;
        """)
        await db.commit()
        logger.debug("Миграция БД успешно завершена!")
