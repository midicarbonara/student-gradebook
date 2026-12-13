"""Сервис бизнес-логики учёта успеваемости и расчёта итогов курса."""

import csv
from datetime import date, datetime
from typing import Dict, List, Optional

from database.repository import GradebookRepository
from models.entities import (
    Achievement,
    Grade,
    Group,
    PracticalWork,
    Student,
    StudentSummary,
)
from services.sorting import SORT_STRATEGIES, StudentSorter


class GradebookService:
    """Объединяет репозиторий, расчёт баллов, валидацию и сортировку."""

    def __init__(self, repo: GradebookRepository) -> None:
        self._repo = repo
        self._sorter = StudentSorter(SORT_STRATEGIES["full_name"])

    @property
    def repository(self) -> GradebookRepository:
        """Возвращает используемый репозиторий БД."""
        return self._repo

    @staticmethod
    def calculate_average(grades: List[Optional[Grade]]) -> float:
        """Вычисляет средний балл по сданным практическим работам."""
        scored = [g.score for g in grades if g is not None]
        if not scored:
            return 0.0
        return round(sum(scored) / len(scored), 2)

    @staticmethod
    def calculate_course_result(
        grades: List[Optional[Grade]],
        total_works: int,
        achievements: List[Achievement],
    ) -> float:
        """Рассчитывает итоговый результат курса с учётом бонусов."""
        if total_works <= 0:
            return 0.0
        earned = sum(g.score for g in grades if g is not None)
        base = earned / total_works
        bonus = sum(ach.bonus_points for ach in achievements)
        return round(min(100.0, base + bonus), 2)

    @staticmethod
    def grade_label(score: float) -> str:
        """Переводит 100-балльный результат в словесную оценку СФУ."""
        if score >= 85.0:
            return "Отлично"
        if score >= 70.0:
            return "Хорошо"
        if score >= 50.0:
            return "Удовлетворительно"
        return "Не зачтено"

    @staticmethod
    def validate_date(date_str: str) -> str:
        """Проверяет корректность даты в формате ГГГГ-ММ-ДД."""
        cleaned = date_str.strip()
        if not cleaned:
            return date.today().isoformat()
        datetime.strptime(cleaned, "%Y-%m-%d")
        return cleaned

    def set_grade(
        self,
        student_id: int,
        work_id: int,
        score: int,
        submitted_at: str = "",
    ) -> None:
        """Валидирует и сохраняет оценку по 100-балльной шкале."""
        if not isinstance(score, int) or not 0 <= score <= 100:
            raise ValueError(
                "Оценка должна быть целым числом от 0 до 100."
            )
        valid_date = self.validate_date(submitted_at)
        self._repo.upsert_grade(
            Grade(
                student_id=student_id,
                work_id=work_id,
                score=score,
                submitted_at=valid_date,
            )
        )

    def get_summaries(
        self,
        group_id: Optional[int] = None,
        enrollment_year: Optional[int] = None,
        sort_key: str = "full_name",
        descending: bool = False,
        search_query: str = "",
    ) -> List[StudentSummary]:
        """Формирует и сортирует сводную таблицу успеваемости."""
        groups_map = {
            g.id: g for g in self._repo.get_all_groups() if g.id is not None
        }
        works = self._repo.get_all_practical_works()
        students = self._repo.get_students(
            group_id=group_id,
            enrollment_year=enrollment_year,
        )
        grades_map = self._repo.get_grades_map()
        ach_map = self._repo.get_student_achievements_map()

        query = search_query.strip().lower()
        summaries: List[StudentSummary] = []

        for student in students:
            if query and query not in student.full_name.lower():
                continue
            sid = student.id or 0
            group = groups_map[student.group_id]
            student_grades = grades_map.get(sid, {})
            grades_by_work: Dict[int, Optional[Grade]] = {
                w.id: student_grades.get(w.id)
                for w in works
                if w.id is not None
            }
            ordered_grades = list(grades_by_work.values())
            achievements = ach_map.get(sid, [])
            avg = self.calculate_average(ordered_grades)
            result = self.calculate_course_result(
                ordered_grades,
                len(works),
                achievements,
            )
            summaries.append(
                StudentSummary(
                    student=student,
                    group=group,
                    grades_by_work=grades_by_work,
                    achievements=achievements,
                    average_score=avg,
                    course_result=result,
                    course_label=self.grade_label(result),
                )
            )

        strategy = SORT_STRATEGIES.get(sort_key, SORT_STRATEGIES["full_name"])
        self._sorter.set_strategy(strategy)
        return self._sorter.sort_students(summaries, descending=descending)

    def compute_statistics(
        self,
        summaries: List[StudentSummary],
        works: List[PracticalWork],
    ) -> Dict[str, object]:
        """Вычисляет агрегированную статистику по текущей выборке."""
        total = len(summaries)
        if total == 0:
            return {
                "total_students": 0,
                "mean_average": 0.0,
                "mean_result": 0.0,
                "excellent": 0,
                "good": 0,
                "satisfactory": 0,
                "failed": 0,
                "completion_pct": 0.0,
            }

        mean_avg = round(
            sum(s.average_score for s in summaries) / total, 2
        )
        mean_res = round(
            sum(s.course_result for s in summaries) / total, 2
        )
        labels = [s.course_label for s in summaries]
        total_cells = total * len(works)
        filled_cells = sum(
            1
            for s in summaries
            for g in s.grades_by_work.values()
            if g is not None
        )
        completion = (
            round((filled_cells / total_cells) * 100.0, 1)
            if total_cells > 0
            else 0.0
        )

        return {
            "total_students": total,
            "mean_average": mean_avg,
            "mean_result": mean_res,
            "excellent": labels.count("Отлично"),
            "good": labels.count("Хорошо"),
            "satisfactory": labels.count("Удовлетворительно"),
            "failed": labels.count("Не зачтено"),
            "completion_pct": completion,
        }

    def export_to_csv(
        self,
        file_path: str,
        summaries: List[StudentSummary],
        works: List[PracticalWork],
    ) -> None:
        """Экспортирует сводную таблицу в CSV (совместимый с MS Excel)."""
        headers = [
            "ФИО",
            "Группа",
            "Форма обучения",
            *[w.title for w in works],
            "Средний балл",
            "Достижений",
            "Итог курса",
            "Оценка",
            "ВК",
            "Git",
        ]
        with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(headers)
            for item in summaries:
                work_scores = [
                    str(item.grades_by_work[w.id].score)
                    if w.id is not None
                    and item.grades_by_work.get(w.id) is not None
                    else "-"
                    for w in works
                ]
                writer.writerow(
                    [
                        item.student.full_name,
                        item.group.display_name,
                        item.student.study_form,
                        *work_scores,
                        f"{item.average_score:.2f}",
                        item.achievements_count,
                        f"{item.course_result:.2f}",
                        item.course_label,
                        item.student.vk_url,
                        item.student.git_url,
                    ]
                )
