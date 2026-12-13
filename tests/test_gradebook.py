"""Модульные тесты репозитория, расчётов, сортировки и экспорта."""

from pathlib import Path
import tempfile
import unittest

from database.connection import DatabaseConnection
from database.repository import GradebookRepository
from database.seed import seed_demo_data
from models.entities import Achievement, Group, PracticalWork, Student
from services.gradebook_service import GradebookService


class GradebookTestCase(unittest.TestCase):
    """Набор тестов бизнес-логики и слоя хранения данных."""

    def setUp(self) -> None:
        self.db = DatabaseConnection(":memory:")
        self.repo = GradebookRepository(self.db)
        seed_demo_data(self.repo)
        self.service = GradebookService(self.repo)

    def tearDown(self) -> None:
        self.db.close()

    def test_seed_creates_groups_works_and_students(self) -> None:
        self.assertEqual(len(self.repo.get_all_groups()), 4)
        self.assertEqual(len(self.repo.get_all_practical_works()), 5)
        self.assertEqual(len(self.repo.get_students()), 11)

    def test_grade_validation_100_point_scale(self) -> None:
        student = self.repo.get_students()[0]
        work = self.repo.get_all_practical_works()[0]
        assert student.id is not None and work.id is not None

        with self.assertRaises(ValueError):
            self.service.set_grade(student.id, work.id, 101, "2026-12-10")
        with self.assertRaises(ValueError):
            self.service.set_grade(student.id, work.id, -5, "2026-12-10")
        with self.assertRaises(ValueError):
            self.service.set_grade(student.id, work.id, 85, "10.12.2026")

        self.service.set_grade(student.id, work.id, 100, "2026-12-14")
        updated = self.repo.get_grades_map()[student.id][work.id]
        self.assertEqual(updated.score, 100)
        self.assertEqual(updated.submitted_at, "2026-12-14")

    def test_auto_average_and_course_result_cap(self) -> None:
        gid = self.repo.add_group(Group(2025, "ЗКИ25-17Б", 1))
        sid = self.repo.add_student(Student("Тестов Иван", gid, "Заочная"))
        works = self.repo.get_all_practical_works()
        for w in works:
            assert w.id is not None
            self.service.set_grade(sid, w.id, 98, "2026-12-10")
        for ach in self.repo.get_all_achievements():
            assert ach.id is not None
            self.repo.assign_achievement(sid, ach.id)

        summary = self.service.get_summaries(group_id=gid)[0]
        self.assertEqual(summary.average_score, 98.0)
        self.assertEqual(summary.course_result, 100.0)
        self.assertEqual(summary.course_label, "Отлично")

    def test_sorting_strategies_all_four_criteria(self) -> None:
        by_name = self.service.get_summaries(sort_key="full_name")
        names = [s.student.full_name.lower() for s in by_name]
        self.assertEqual(names, sorted(names))

        by_avg = self.service.get_summaries(
            sort_key="average_score", descending=True
        )
        avgs = [s.average_score for s in by_avg]
        self.assertEqual(avgs, sorted(avgs, reverse=True))

        by_ach = self.service.get_summaries(
            sort_key="achievements", descending=True
        )
        achs = [s.achievements_count for s in by_ach]
        self.assertEqual(achs, sorted(achs, reverse=True))

        by_res = self.service.get_summaries(
            sort_key="course_result", descending=True
        )
        res = [s.course_result for s in by_res]
        self.assertEqual(res, sorted(res, reverse=True))

    def test_stream_group_filter_and_search(self) -> None:
        stream_2024 = self.service.get_summaries(enrollment_year=2024)
        self.assertEqual(len(stream_2024), 10)
        stream_2023 = self.service.get_summaries(enrollment_year=2023)
        self.assertEqual(len(stream_2023), 1)

        found = self.service.get_summaries(search_query="Люкшин")
        self.assertEqual(len(found), 1)
        self.assertEqual(
            found[0].student.full_name, "Люкшин Владислав Сергеевич"
        )

    def test_crud_practical_work_and_achievement(self) -> None:
        wid = self.repo.add_practical_work(
            PracticalWork("ПР №6", "Дополнительная работа", 100)
        )
        self.assertEqual(len(self.repo.get_all_practical_works()), 6)
        self.repo.delete_practical_work(wid)
        self.assertEqual(len(self.repo.get_all_practical_works()), 5)

        aid = self.repo.add_achievement(
            Achievement("Олимпиада", "Призёр олимпиады по программированию", 6)
        )
        self.assertEqual(len(self.repo.get_all_achievements()), 5)
        self.repo.delete_achievement(aid)
        self.assertEqual(len(self.repo.get_all_achievements()), 4)

    def test_statistics_and_csv_export(self) -> None:
        works = self.repo.get_all_practical_works()
        summaries = self.service.get_summaries(enrollment_year=2024)
        stats = self.service.compute_statistics(summaries, works)
        self.assertEqual(stats["total_students"], 10)
        self.assertGreater(stats["mean_average"], 70.0)

        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "export.csv"
            self.service.export_to_csv(str(csv_path), summaries, works)
            content = csv_path.read_text(encoding="utf-8-sig")
            self.assertIn("Люкшин Владислав Сергеевич", content)
            self.assertIn("Средний балл", content)


if __name__ == "__main__":
    unittest.main()
