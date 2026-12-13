"""Паттерн Strategy для сортировки сводных записей успеваемости."""

from abc import ABC, abstractmethod
from typing import Dict, List

from models.entities import StudentSummary


class SortStrategy(ABC):
    """Абстрактная стратегия сортировки списка студентов."""

    name: str = ""

    @abstractmethod
    def sort(
        self,
        summaries: List[StudentSummary],
        descending: bool = False,
    ) -> List[StudentSummary]:
        """Возвращает новый отсортированный список сводных записей."""


class SortByFullNameStrategy(SortStrategy):
    """Сортировка студентов по ФИО в алфавитном порядке."""

    name = "По ФИО"

    def sort(
        self,
        summaries: List[StudentSummary],
        descending: bool = False,
    ) -> List[StudentSummary]:
        return sorted(
            summaries,
            key=lambda item: item.student.full_name.lower(),
            reverse=descending,
        )


class SortByAverageScoreStrategy(SortStrategy):
    """Сортировка студентов по среднему баллу за текущие работы."""

    name = "По среднему баллу"

    def sort(
        self,
        summaries: List[StudentSummary],
        descending: bool = False,
    ) -> List[StudentSummary]:
        return sorted(
            summaries,
            key=lambda item: (
                item.average_score,
                item.student.full_name.lower(),
            ),
            reverse=descending,
        )


class SortByAchievementsCountStrategy(SortStrategy):
    """Сортировка студентов по количеству полученных достижений."""

    name = "По количеству достижений"

    def sort(
        self,
        summaries: List[StudentSummary],
        descending: bool = False,
    ) -> List[StudentSummary]:
        return sorted(
            summaries,
            key=lambda item: (
                item.achievements_count,
                item.average_score,
            ),
            reverse=descending,
        )


class SortByCourseResultStrategy(SortStrategy):
    """Сортировка студентов по итоговому результату курса."""

    name = "По результатам курса"

    def sort(
        self,
        summaries: List[StudentSummary],
        descending: bool = False,
    ) -> List[StudentSummary]:
        return sorted(
            summaries,
            key=lambda item: (
                item.course_result,
                item.average_score,
                item.achievements_count,
            ),
            reverse=descending,
        )


class StudentSorter:
    """Контекст паттерна Strategy для переключения алгоритмов сортировки."""

    def __init__(self, strategy: SortStrategy) -> None:
        self._strategy = strategy

    @property
    def strategy(self) -> SortStrategy:
        """Возвращает текущую стратегию сортировки."""
        return self._strategy

    def set_strategy(self, strategy: SortStrategy) -> None:
        """Заменяет стратегию сортировки во время выполнения."""
        self._strategy = strategy

    def sort_students(
        self,
        summaries: List[StudentSummary],
        descending: bool = False,
    ) -> List[StudentSummary]:
        """Выполняет сортировку при помощи установленной стратегии."""
        return self._strategy.sort(summaries, descending=descending)


SORT_STRATEGIES: Dict[str, SortStrategy] = {
    "full_name": SortByFullNameStrategy(),
    "average_score": SortByAverageScoreStrategy(),
    "achievements": SortByAchievementsCountStrategy(),
    "course_result": SortByCourseResultStrategy(),
}
