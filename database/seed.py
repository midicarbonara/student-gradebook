"""Начальное заполнение базы данных демонстрационными данными."""

from database.repository import GradebookRepository
from models.entities import (
    Achievement,
    Grade,
    Group,
    PracticalWork,
    Student,
)


def seed_demo_data(repo: GradebookRepository) -> None:
    """Заполняет пустую БД реалистичным примером потока ИКИТ СФУ."""
    if repo.get_all_groups():
        return

    g1 = repo.add_group(Group(2024, "ЗКИ24-17Б", 1))
    g2 = repo.add_group(Group(2024, "ЗКИ24-17Б", 2))
    g3 = repo.add_group(Group(2024, "ЗКИ24-16Б", 1))
    g4 = repo.add_group(Group(2023, "ЗКИ23-17Б", 1))

    works = [
        repo.add_practical_work(
            PracticalWork(
                "ПР №1",
                "Сбор требований и анализ предметной области",
            )
        ),
        repo.add_practical_work(
            PracticalWork(
                "ПР №2",
                "Проектирование UML-диаграмм и архитектуры",
            )
        ),
        repo.add_practical_work(
            PracticalWork(
                "ПР №3",
                "Проектирование реляционной БД и паттерн Repository",
            )
        ),
        repo.add_practical_work(
            PracticalWork(
                "ПР №4",
                "Реализация паттернов проектирования и интерфейса",
            )
        ),
        repo.add_practical_work(
            PracticalWork(
                "ПР №5",
                "Тестирование, рефакторинг и оформление отчёта по СТУ",
            )
        ),
    ]

    ach_early = repo.add_achievement(
        Achievement(
            "Досрочная сдача",
            "Все работы сданы раньше установленного срока",
            5,
        )
    )
    ach_clean = repo.add_achievement(
        Achievement(
            "Чистый код",
            "Отсутствие замечаний по PEP8 и запахам кода",
            4,
        )
    )
    ach_docs = repo.add_achievement(
        Achievement(
            "Образцовый отчёт",
            "Отчёт оформлен строго по СТО СФУ без правок",
            3,
        )
    )
    ach_tests = repo.add_achievement(
        Achievement(
            "Покрытие тестами",
            "Написан полный набор модульных тестов",
            4,
        )
    )

    demo_students = [
        (
            Student(
                "Люкшин Владислав Сергеевич",
                g1,
                "Заочная",
                "https://vk.com/vlyukshin",
                "https://github.com/vlyukshin",
            ),
            [95, 92, 96, 94, 98],
            [ach_clean, ach_docs, ach_tests],
        ),
        (
            Student(
                "Грибенщиков Алексей Сергеевич",
                g1,
                "Заочная",
                "https://vk.com/agribenshchikov",
                "https://github.com/agribenshchikov",
            ),
            [88, 90, 85, 89, 92],
            [ach_early, ach_clean],
        ),
        (
            Student(
                "Бояровская Анастасия Евгеньевна",
                g1,
                "Заочная",
                "https://vk.com/aboyarovskaya",
                "https://github.com/aboyarovskaya",
            ),
            [92, 86, 90, 84, 88],
            [ach_docs],
        ),
        (
            Student(
                "Засыпкин Семён Владимирович",
                g1,
                "Заочная",
                "https://vk.com/szasypkin",
                "https://github.com/szasypkin",
            ),
            [78, 82, 75, 80, None],
            [ach_clean],
        ),
        (
            Student(
                "Иванникова Софья Сергеевна",
                g1,
                "Заочная",
                "https://vk.com/sivannikova",
                "https://github.com/sivannikova",
            ),
            [84, 79, 88, 81, 86],
            [ach_early],
        ),
        (
            Student(
                "Лезнёв Данил Иванович",
                g2,
                "Заочная",
                "https://vk.com/dleznev",
                "https://github.com/dleznev",
            ),
            [90, 91, 87, 93, 95],
            [ach_early, ach_tests],
        ),
        (
            Student(
                "Коломоец Петр Евгеньевич",
                g2,
                "Заочная",
                "https://vk.com/pkolomoets",
                "https://github.com/pkolomoets",
            ),
            [68, 72, 65, 70, None],
            [],
        ),
        (
            Student(
                "Палухин Никита Олегович",
                g2,
                "Заочная",
                "https://vk.com/npalukhin",
                "https://github.com/npalukhin",
            ),
            [75, 80, 74, 78, 82],
            [ach_docs],
        ),
        (
            Student(
                "Степанов Александр Сергеевич",
                g3,
                "Заочная",
                "https://vk.com/astepanov",
                "https://github.com/astepanov",
            ),
            [62, 58, 64, None, None],
            [],
        ),
        (
            Student(
                "Миронов Андрей Павлович",
                g3,
                "Очно-заочная",
                "https://vk.com/amironov",
                "https://github.com/amironov",
            ),
            [85, 88, 84, 86, 90],
            [ach_clean, ach_tests],
        ),
        (
            Student(
                "Соколов Дмитрий Игоревич",
                g4,
                "Очная",
                "https://vk.com/dsokolov",
                "https://github.com/dsokolov",
            ),
            [91, 94, 89, 92, 96],
            [ach_early, ach_clean, ach_docs],
        ),
    ]

    dates = [
        "2026-10-12",
        "2026-10-28",
        "2026-11-15",
        "2026-12-02",
        "2026-12-12",
    ]
    for student, scores, ach_list in demo_students:
        sid = repo.add_student(student)
        for work_id, score, dt in zip(works, scores, dates):
            if score is not None:
                repo.upsert_grade(Grade(sid, work_id, score, dt))
        for aid in ach_list:
            repo.assign_achievement(sid, aid, "2026-12-10")
