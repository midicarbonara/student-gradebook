"""Паттерн Repository для CRUD-операций над таблицами успеваемости."""

from datetime import date
from typing import Dict, List, Optional

from database.connection import DatabaseConnection
from models.entities import (
    Achievement,
    Grade,
    Group,
    PracticalWork,
    Student,
)


class GradebookRepository:
    """Репозиторий для доступа к группам, студентам, работам и оценкам."""

    def __init__(self, db: DatabaseConnection) -> None:
        self._db = db

    # ------------------------------------------------------------------
    # Группы
    # ------------------------------------------------------------------

    def add_group(self, group: Group) -> int:
        """Добавляет учебную группу и возвращает её идентификатор."""
        cur = self._db.connection.execute(
            """
            INSERT INTO groups (
                enrollment_year, group_number, subgroup_number
            )
            VALUES (?, ?, ?)
            """,
            (
                group.enrollment_year,
                group.group_number.strip(),
                group.subgroup_number,
            ),
        )
        self._db.connection.commit()
        return int(cur.lastrowid)

    def get_all_groups(self) -> List[Group]:
        """Возвращает все учебные группы, отсортированные по потоку."""
        rows = self._db.connection.execute(
            """
            SELECT id, enrollment_year, group_number, subgroup_number
            FROM groups
            ORDER BY enrollment_year DESC, group_number ASC,
                     subgroup_number ASC
            """
        ).fetchall()
        return [
            Group(
                id=row["id"],
                enrollment_year=row["enrollment_year"],
                group_number=row["group_number"],
                subgroup_number=row["subgroup_number"],
            )
            for row in rows
        ]

    def get_enrollment_years(self) -> List[int]:
        """Возвращает список уникальных годов зачисления (потоков)."""
        rows = self._db.connection.execute(
            """
            SELECT DISTINCT enrollment_year
            FROM groups
            ORDER BY enrollment_year DESC
            """
        ).fetchall()
        return [int(row["enrollment_year"]) for row in rows]

    def delete_group(self, group_id: int) -> None:
        """Удаляет группу и связанные записи студентов."""
        self._db.connection.execute(
            "DELETE FROM groups WHERE id = ?",
            (group_id,),
        )
        self._db.connection.commit()

    # ------------------------------------------------------------------
    # Студенты
    # ------------------------------------------------------------------

    def add_student(self, student: Student) -> int:
        """Добавляет студента и возвращает его идентификатор."""
        cur = self._db.connection.execute(
            """
            INSERT INTO students (
                full_name, group_id, study_form, vk_url, git_url
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                student.full_name.strip(),
                student.group_id,
                student.study_form.strip(),
                student.vk_url.strip(),
                student.git_url.strip(),
            ),
        )
        self._db.connection.commit()
        return int(cur.lastrowid)

    def update_student(self, student: Student) -> None:
        """Обновляет данные существующего студента."""
        if student.id is None:
            raise ValueError("Не указан идентификатор студента.")
        self._db.connection.execute(
            """
            UPDATE students
            SET full_name = ?, group_id = ?, study_form = ?,
                vk_url = ?, git_url = ?
            WHERE id = ?
            """,
            (
                student.full_name.strip(),
                student.group_id,
                student.study_form.strip(),
                student.vk_url.strip(),
                student.git_url.strip(),
                student.id,
            ),
        )
        self._db.connection.commit()

    def delete_student(self, student_id: int) -> None:
        """Удаляет студента по идентификатору."""
        self._db.connection.execute(
            "DELETE FROM students WHERE id = ?",
            (student_id,),
        )
        self._db.connection.commit()

    def get_students(
        self,
        group_id: Optional[int] = None,
        enrollment_year: Optional[int] = None,
    ) -> List[Student]:
        """Возвращает студентов с опциональной фильтрацией по группе/потоку."""
        query = """
            SELECT s.id, s.full_name, s.group_id, s.study_form,
                   s.vk_url, s.git_url
            FROM students s
            JOIN groups g ON g.id = s.group_id
            WHERE 1 = 1
        """
        params: List[object] = []
        if group_id is not None:
            query += " AND s.group_id = ?"
            params.append(group_id)
        if enrollment_year is not None:
            query += " AND g.enrollment_year = ?"
            params.append(enrollment_year)
        query += " ORDER BY s.full_name ASC"

        rows = self._db.connection.execute(query, params).fetchall()
        return [
            Student(
                id=row["id"],
                full_name=row["full_name"],
                group_id=row["group_id"],
                study_form=row["study_form"],
                vk_url=row["vk_url"],
                git_url=row["git_url"],
            )
            for row in rows
        ]

    # ------------------------------------------------------------------
    # Практические работы
    # ------------------------------------------------------------------

    def add_practical_work(self, work: PracticalWork) -> int:
        """Добавляет практическую работу в курс."""
        cur = self._db.connection.execute(
            """
            INSERT INTO practical_works (title, description, max_score)
            VALUES (?, ?, ?)
            """,
            (work.title.strip(), work.description.strip(), work.max_score),
        )
        self._db.connection.commit()
        return int(cur.lastrowid)

    def get_all_practical_works(self) -> List[PracticalWork]:
        """Возвращает список практических работ курса."""
        rows = self._db.connection.execute(
            """
            SELECT id, title, description, max_score
            FROM practical_works
            ORDER BY id ASC
            """
        ).fetchall()
        return [
            PracticalWork(
                id=row["id"],
                title=row["title"],
                description=row["description"],
                max_score=row["max_score"],
            )
            for row in rows
        ]

    def delete_practical_work(self, work_id: int) -> None:
        """Удаляет практическую работу и связанные с ней оценки."""
        self._db.connection.execute(
            "DELETE FROM practical_works WHERE id = ?",
            (work_id,),
        )
        self._db.connection.commit()

    # ------------------------------------------------------------------
    # Оценки (100-балльная шкала)
    # ------------------------------------------------------------------

    def upsert_grade(self, grade: Grade) -> None:
        """Выставляет или обновляет оценку студента за работу."""
        if not 0 <= grade.score <= 100:
            raise ValueError("Оценка должна быть в диапазоне от 0 до 100.")
        self._db.connection.execute(
            """
            INSERT INTO grades (student_id, work_id, score, submitted_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(student_id, work_id) DO UPDATE SET
                score = excluded.score,
                submitted_at = excluded.submitted_at
            """,
            (
                grade.student_id,
                grade.work_id,
                grade.score,
                grade.submitted_at,
            ),
        )
        self._db.connection.commit()

    def delete_grade(self, student_id: int, work_id: int) -> None:
        """Удаляет оценку студента за указанную работу."""
        self._db.connection.execute(
            "DELETE FROM grades WHERE student_id = ? AND work_id = ?",
            (student_id, work_id),
        )
        self._db.connection.commit()

    def get_grades_map(self) -> Dict[int, Dict[int, Grade]]:
        """Возвращает словарь оценок вида {student_id: {work_id: Grade}}."""
        rows = self._db.connection.execute(
            """
            SELECT id, student_id, work_id, score, submitted_at
            FROM grades
            """
        ).fetchall()
        result: Dict[int, Dict[int, Grade]] = {}
        for row in rows:
            grade = Grade(
                id=row["id"],
                student_id=row["student_id"],
                work_id=row["work_id"],
                score=row["score"],
                submitted_at=row["submitted_at"],
            )
            result.setdefault(grade.student_id, {})[grade.work_id] = grade
        return result

    # ------------------------------------------------------------------
    # Достижения
    # ------------------------------------------------------------------

    def add_achievement(self, achievement: Achievement) -> int:
        """Добавляет новое достижение в справочник."""
        cur = self._db.connection.execute(
            """
            INSERT INTO achievements (title, description, bonus_points)
            VALUES (?, ?, ?)
            """,
            (
                achievement.title.strip(),
                achievement.description.strip(),
                achievement.bonus_points,
            ),
        )
        self._db.connection.commit()
        return int(cur.lastrowid)

    def get_all_achievements(self) -> List[Achievement]:
        """Возвращает все доступные достижения курса."""
        rows = self._db.connection.execute(
            """
            SELECT id, title, description, bonus_points
            FROM achievements
            ORDER BY id ASC
            """
        ).fetchall()
        return [
            Achievement(
                id=row["id"],
                title=row["title"],
                description=row["description"],
                bonus_points=row["bonus_points"],
            )
            for row in rows
        ]

    def delete_achievement(self, achievement_id: int) -> None:
        """Удаляет достижение из справочника."""
        self._db.connection.execute(
            "DELETE FROM achievements WHERE id = ?",
            (achievement_id,),
        )
        self._db.connection.commit()

    def assign_achievement(
        self,
        student_id: int,
        achievement_id: int,
        awarded_at: Optional[str] = None,
    ) -> None:
        """Присваивает достижение выбранному студенту."""
        stamp = awarded_at or date.today().isoformat()
        self._db.connection.execute(
            """
            INSERT OR IGNORE INTO student_achievements (
                student_id, achievement_id, awarded_at
            )
            VALUES (?, ?, ?)
            """,
            (student_id, achievement_id, stamp),
        )
        self._db.connection.commit()

    def revoke_achievement(
        self,
        student_id: int,
        achievement_id: int,
    ) -> None:
        """Снимает достижение со студента."""
        self._db.connection.execute(
            """
            DELETE FROM student_achievements
            WHERE student_id = ? AND achievement_id = ?
            """,
            (student_id, achievement_id),
        )
        self._db.connection.commit()

    def get_student_achievements_map(self) -> Dict[int, List[Achievement]]:
        """Возвращает словарь достижений {student_id: [Achievement, ...]}."""
        rows = self._db.connection.execute(
            """
            SELECT sa.student_id, a.id, a.title, a.description,
                   a.bonus_points
            FROM student_achievements sa
            JOIN achievements a ON a.id = sa.achievement_id
            ORDER BY sa.awarded_at ASC
            """
        ).fetchall()
        result: Dict[int, List[Achievement]] = {}
        for row in rows:
            ach = Achievement(
                id=row["id"],
                title=row["title"],
                description=row["description"],
                bonus_points=row["bonus_points"],
            )
            result.setdefault(int(row["student_id"]), []).append(ach)
        return result
