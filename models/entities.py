"""Сущности предметной области для учёта успеваемости студентов."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


STUDY_FORMS = ("Очная", "Заочная", "Очно-заочная")


@dataclass
class Group:
    """Учебная группа студентов."""

    enrollment_year: int
    group_number: str
    subgroup_number: int = 1
    id: Optional[int] = None

    @property
    def display_name(self) -> str:
        """Возвращает читаемое обозначение группы с подгруппой."""
        return f"{self.group_number} ({self.subgroup_number} подгр.)"


@dataclass
class Student:
    """Карточка студента."""

    full_name: str
    group_id: int
    study_form: str = "Заочная"
    vk_url: str = ""
    git_url: str = ""
    id: Optional[int] = None


@dataclass
class PracticalWork:
    """Практическая работа в рамках учебного курса."""

    title: str
    description: str = ""
    max_score: int = 100
    id: Optional[int] = None


@dataclass
class Grade:
    """Оценка студента за защиту практической работы."""

    student_id: int
    work_id: int
    score: int
    submitted_at: str
    id: Optional[int] = None


@dataclass
class Achievement:
    """Учебное достижение студента."""

    title: str
    description: str = ""
    bonus_points: int = 5
    id: Optional[int] = None


@dataclass
class StudentSummary:
    """Сводная строка успеваемости студента для отображения в таблицах."""

    student: Student
    group: Group
    grades_by_work: Dict[int, Optional[Grade]] = field(default_factory=dict)
    achievements: List[Achievement] = field(default_factory=list)
    average_score: float = 0.0
    course_result: float = 0.0
    course_label: str = "Не зачтено"

    @property
    def achievements_count(self) -> int:
        """Возвращает количество достижений студента."""
        return len(self.achievements)
