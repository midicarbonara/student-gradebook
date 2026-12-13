"""Управление подключением к SQLite и инициализация схемы БД."""

import sqlite3
from pathlib import Path


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    enrollment_year INTEGER NOT NULL,
    group_number TEXT NOT NULL,
    subgroup_number INTEGER NOT NULL DEFAULT 1,
    UNIQUE(enrollment_year, group_number, subgroup_number)
);

CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    group_id INTEGER NOT NULL,
    study_form TEXT NOT NULL DEFAULT 'Заочная',
    vk_url TEXT NOT NULL DEFAULT '',
    git_url TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS practical_works (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT '',
    max_score INTEGER NOT NULL DEFAULT 100
        CHECK (max_score > 0 AND max_score <= 100)
);

CREATE TABLE IF NOT EXISTS grades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    work_id INTEGER NOT NULL,
    score INTEGER NOT NULL CHECK (score >= 0 AND score <= 100),
    submitted_at TEXT NOT NULL,
    UNIQUE(student_id, work_id),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (work_id) REFERENCES practical_works(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS achievements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT '',
    bonus_points INTEGER NOT NULL DEFAULT 5
        CHECK (bonus_points >= 0 AND bonus_points <= 20)
);

CREATE TABLE IF NOT EXISTS student_achievements (
    student_id INTEGER NOT NULL,
    achievement_id INTEGER NOT NULL,
    awarded_at TEXT NOT NULL,
    PRIMARY KEY (student_id, achievement_id),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (achievement_id)
        REFERENCES achievements(id) ON DELETE CASCADE
);
"""


class DatabaseConnection:
    """Инкапсулирует соединение с файлом БД SQLite и создание таблиц."""

    def __init__(self, db_path: str = "gradebook.db") -> None:
        self.db_path = db_path
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON;")
        self.initialize_schema()

    @property
    def connection(self) -> sqlite3.Connection:
        """Возвращает активное соединение SQLite."""
        return self._conn

    def initialize_schema(self) -> None:
        """Создаёт необходимые таблицы при первом запуске."""
        self._conn.executescript(SCHEMA_SQL)
        self._conn.commit()

    def close(self) -> None:
        """Корректно закрывает соединение с БД."""
        self._conn.close()
