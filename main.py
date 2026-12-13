"""Точка входа десктопного приложения учёта успеваемости студентов."""

from pathlib import Path
import tkinter as tk

from database.connection import DatabaseConnection
from database.repository import GradebookRepository
from database.seed import seed_demo_data
from services.gradebook_service import GradebookService
from ui.main_window import GradebookApp


def main() -> None:
    """Инициализирует БД, сервисы и запускает главный цикл GUI."""
    db_path = str(Path(__file__).resolve().parent / "gradebook.db")
    db = DatabaseConnection(db_path)
    repo = GradebookRepository(db)
    seed_demo_data(repo)
    service = GradebookService(repo)

    root = tk.Tk()
    GradebookApp(root, service)
    try:
        root.mainloop()
    finally:
        db.close()


if __name__ == "__main__":
    main()
