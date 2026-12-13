"""Модальные диалоги создания и редактирования сущностей курса."""

from datetime import date
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable, List, Optional

from models.entities import (
    Achievement,
    Group,
    PracticalWork,
    STUDY_FORMS,
    Student,
)
from ui.styles import BG_APP


class BaseDialog(tk.Toplevel):
    """Базовое модальное окно с центрированием относительно родителя."""

    def __init__(self, parent: tk.Misc, title: str, width: int = 440) -> None:
        super().__init__(parent)
        self.title(title)
        self.configure(bg=BG_APP)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.result: Optional[object] = None

        self.body = ttk.Frame(self, padding=16)
        self.body.pack(fill=tk.BOTH, expand=True)
        self._width = width

    def finalize_geometry(self) -> None:
        """Центрирует окно после наполнения виджетами."""
        self.update_idletasks()
        height = self.winfo_reqheight()
        px = self.master.winfo_rootx()
        py = self.master.winfo_rooty()
        pw = self.master.winfo_width()
        ph = self.master.winfo_height()
        x = max(20, px + (pw - self._width) // 2)
        y = max(20, py + (ph - height) // 2)
        self.geometry(f"{self._width}x{height}+{x}+{y}")


class StudentDialog(BaseDialog):
    """Диалог добавления или редактирования карточки студента."""

    def __init__(
        self,
        parent: tk.Misc,
        groups: List[Group],
        student: Optional[Student] = None,
    ) -> None:
        title = (
            "Редактирование студента"
            if student is not None
            else "Добавление студента"
        )
        super().__init__(parent, title, width=480)
        self._groups = groups
        self._student = student

        self.name_var = tk.StringVar(
            value=student.full_name if student else ""
        )
        self.form_var = tk.StringVar(
            value=student.study_form if student else STUDY_FORMS[1]
        )
        self.vk_var = tk.StringVar(value=student.vk_url if student else "")
        self.git_var = tk.StringVar(value=student.git_url if student else "")

        group_labels = [g.display_name for g in groups]
        default_group = group_labels[0] if group_labels else ""
        if student is not None:
            for g in groups:
                if g.id == student.group_id:
                    default_group = g.display_name
                    break
        self.group_var = tk.StringVar(value=default_group)

        self._build_form(group_labels)
        self.finalize_geometry()

    def _build_form(self, group_labels: List[str]) -> None:
        fields = [
            ("ФИО студента *:", self.name_var),
            ("Ссылка на ВК:", self.vk_var),
            ("Ссылка на GitLab/GitHub:", self.git_var),
        ]
        row = 0
        ttk.Label(self.body, text=fields[0][0]).grid(
            row=row, column=0, sticky=tk.W, pady=4
        )
        ttk.Entry(self.body, textvariable=self.name_var, width=38).grid(
            row=row, column=1, sticky=tk.EW, pady=4
        )
        row += 1

        ttk.Label(self.body, text="Учебная группа *:").grid(
            row=row, column=0, sticky=tk.W, pady=4
        )
        ttk.Combobox(
            self.body,
            textvariable=self.group_var,
            values=group_labels,
            state="readonly",
            width=35,
        ).grid(row=row, column=1, sticky=tk.EW, pady=4)
        row += 1

        ttk.Label(self.body, text="Форма обучения:").grid(
            row=row, column=0, sticky=tk.W, pady=4
        )
        ttk.Combobox(
            self.body,
            textvariable=self.form_var,
            values=list(STUDY_FORMS),
            state="readonly",
            width=35,
        ).grid(row=row, column=1, sticky=tk.EW, pady=4)
        row += 1

        for label, var in fields[1:]:
            ttk.Label(self.body, text=label).grid(
                row=row, column=0, sticky=tk.W, pady=4
            )
            ttk.Entry(self.body, textvariable=var, width=38).grid(
                row=row, column=1, sticky=tk.EW, pady=4
            )
            row += 1

        self.body.columnconfigure(1, weight=1)
        btns = ttk.Frame(self.body)
        btns.grid(row=row, column=0, columnspan=2, sticky=tk.E, pady=(12, 0))
        ttk.Button(
            btns,
            text="Отмена",
            style="Secondary.TButton",
            command=self.destroy,
        ).pack(side=tk.RIGHT, padx=(8, 0))
        ttk.Button(
            btns,
            text="Сохранить",
            style="Accent.TButton",
            command=self._on_save,
        ).pack(side=tk.RIGHT)

    def _on_save(self) -> None:
        name = self.name_var.get().strip()
        if not name:
            messagebox.showwarning("Проверка", "Введите ФИО студента.")
            return
        selected_group = next(
            (
                g
                for g in self._groups
                if g.display_name == self.group_var.get()
            ),
            None,
        )
        if selected_group is None or selected_group.id is None:
            messagebox.showwarning("Проверка", "Выберите учебную группу.")
            return
        self.result = Student(
            id=self._student.id if self._student else None,
            full_name=name,
            group_id=selected_group.id,
            study_form=self.form_var.get(),
            vk_url=self.vk_var.get().strip(),
            git_url=self.git_var.get().strip(),
        )
        self.destroy()


class GradeDialog(BaseDialog):
    """Диалог выставления или изменения оценки по 100-балльной шкале."""

    def __init__(
        self,
        parent: tk.Misc,
        student: Student,
        works: List[PracticalWork],
        existing_scores: dict,
        on_delete: Optional[Callable[[int, int], None]] = None,
    ) -> None:
        super().__init__(parent, "Выставление оценки (0–100)", width=460)
        self._student = student
        self._works = works
        self._existing = existing_scores
        self._on_delete = on_delete

        work_titles = [w.title for w in works]
        self.work_var = tk.StringVar(
            value=work_titles[0] if work_titles else ""
        )
        self.score_var = tk.StringVar()
        self.date_var = tk.StringVar(value=date.today().isoformat())

        self._build_form(work_titles)
        self._sync_existing()
        self.finalize_geometry()

    def _build_form(self, work_titles: List[str]) -> None:
        ttk.Label(
            self.body,
            text=f"Студент: {self._student.full_name}",
            style="Section.TLabel",
        ).grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=(0, 8))

        ttk.Label(self.body, text="Практическая работа:").grid(
            row=1, column=0, sticky=tk.W, pady=4
        )
        combo = ttk.Combobox(
            self.body,
            textvariable=self.work_var,
            values=work_titles,
            state="readonly",
            width=32,
        )
        combo.grid(row=1, column=1, sticky=tk.EW, pady=4)
        combo.bind("<<ComboboxSelected>>", lambda _e: self._sync_existing())

        ttk.Label(self.body, text="Оценка (0–100):").grid(
            row=2, column=0, sticky=tk.W, pady=4
        )
        ttk.Entry(self.body, textvariable=self.score_var, width=16).grid(
            row=2, column=1, sticky=tk.W, pady=4
        )

        ttk.Label(self.body, text="Дата сдачи (ГГГГ-ММ-ДД):").grid(
            row=3, column=0, sticky=tk.W, pady=4
        )
        ttk.Entry(self.body, textvariable=self.date_var, width=16).grid(
            row=3, column=1, sticky=tk.W, pady=4
        )

        self.body.columnconfigure(1, weight=1)
        btns = ttk.Frame(self.body)
        btns.grid(row=4, column=0, columnspan=2, sticky=tk.EW, pady=(14, 0))
        if self._on_delete is not None:
            ttk.Button(
                btns,
                text="Удалить оценку",
                style="Secondary.TButton",
                command=self._delete_current,
            ).pack(side=tk.LEFT)
        ttk.Button(
            btns,
            text="Отмена",
            style="Secondary.TButton",
            command=self.destroy,
        ).pack(side=tk.RIGHT, padx=(8, 0))
        ttk.Button(
            btns,
            text="Сохранить",
            style="Accent.TButton",
            command=self._on_save,
        ).pack(side=tk.RIGHT)

    def _current_work(self) -> Optional[PracticalWork]:
        return next(
            (w for w in self._works if w.title == self.work_var.get()),
            None,
        )

    def _sync_existing(self) -> None:
        work = self._current_work()
        if work is None or work.id is None:
            return
        grade = self._existing.get(work.id)
        if grade is not None:
            self.score_var.set(str(grade.score))
            self.date_var.set(grade.submitted_at)
        else:
            self.score_var.set("")
            self.date_var.set(date.today().isoformat())

    def _delete_current(self) -> None:
        work = self._current_work()
        if (
            self._on_delete
            and work is not None
            and work.id is not None
            and self._student.id is not None
        ):
            self._on_delete(self._student.id, work.id)
            self.result = "deleted"
            self.destroy()

    def _on_save(self) -> None:
        work = self._current_work()
        if work is None or work.id is None:
            messagebox.showwarning("Проверка", "Выберите работу.")
            return
        try:
            score = int(self.score_var.get().strip())
        except ValueError:
            messagebox.showwarning(
                "Проверка", "Оценка должна быть целым числом от 0 до 100."
            )
            return
        if not 0 <= score <= 100:
            messagebox.showwarning(
                "Проверка", "Оценка должна быть в диапазоне от 0 до 100."
            )
            return
        self.result = (work.id, score, self.date_var.get().strip())
        self.destroy()


class GroupDialog(BaseDialog):
    """Диалог создания новой учебной группы."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, "Добавление учебной группы", width=400)
        self.year_var = tk.StringVar(value="2024")
        self.number_var = tk.StringVar(value="ЗКИ24-18Б")
        self.sub_var = tk.StringVar(value="1")

        rows = [
            ("Год зачисления:", self.year_var),
            ("Номер группы:", self.number_var),
            ("Номер подгруппы:", self.sub_var),
        ]
        for idx, (label, var) in enumerate(rows):
            ttk.Label(self.body, text=label).grid(
                row=idx, column=0, sticky=tk.W, pady=4
            )
            ttk.Entry(self.body, textvariable=var, width=26).grid(
                row=idx, column=1, sticky=tk.EW, pady=4
            )

        self.body.columnconfigure(1, weight=1)
        btns = ttk.Frame(self.body)
        btns.grid(row=3, column=0, columnspan=2, sticky=tk.E, pady=(12, 0))
        ttk.Button(
            btns,
            text="Отмена",
            style="Secondary.TButton",
            command=self.destroy,
        ).pack(side=tk.RIGHT, padx=(8, 0))
        ttk.Button(
            btns,
            text="Добавить",
            style="Accent.TButton",
            command=self._on_save,
        ).pack(side=tk.RIGHT)
        self.finalize_geometry()

    def _on_save(self) -> None:
        try:
            year = int(self.year_var.get().strip())
            subgroup = int(self.sub_var.get().strip())
        except ValueError:
            messagebox.showwarning(
                "Проверка", "Год и подгруппа должны быть числами."
            )
            return
        number = self.number_var.get().strip()
        if not number:
            messagebox.showwarning("Проверка", "Введите номер группы.")
            return
        self.result = Group(year, number, subgroup)
        self.destroy()


class PracticalWorkDialog(BaseDialog):
    """Диалог добавления практической работы."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, "Добавление практической работы", width=460)
        self.title_var = tk.StringVar()
        self.desc_var = tk.StringVar()
        self.max_var = tk.StringVar(value="100")

        rows = [
            ("Название работы *:", self.title_var),
            ("Описание:", self.desc_var),
            ("Макс. балл (до 100):", self.max_var),
        ]
        for idx, (label, var) in enumerate(rows):
            ttk.Label(self.body, text=label).grid(
                row=idx, column=0, sticky=tk.W, pady=4
            )
            ttk.Entry(self.body, textvariable=var, width=32).grid(
                row=idx, column=1, sticky=tk.EW, pady=4
            )

        self.body.columnconfigure(1, weight=1)
        btns = ttk.Frame(self.body)
        btns.grid(row=3, column=0, columnspan=2, sticky=tk.E, pady=(12, 0))
        ttk.Button(
            btns,
            text="Отмена",
            style="Secondary.TButton",
            command=self.destroy,
        ).pack(side=tk.RIGHT, padx=(8, 0))
        ttk.Button(
            btns,
            text="Добавить",
            style="Accent.TButton",
            command=self._on_save,
        ).pack(side=tk.RIGHT)
        self.finalize_geometry()

    def _on_save(self) -> None:
        title = self.title_var.get().strip()
        if not title:
            messagebox.showwarning("Проверка", "Введите название работы.")
            return
        try:
            max_score = int(self.max_var.get().strip())
        except ValueError:
            messagebox.showwarning(
                "Проверка", "Макс. балл должен быть числом."
            )
            return
        if not 1 <= max_score <= 100:
            messagebox.showwarning(
                "Проверка", "Макс. балл должен быть от 1 до 100."
            )
            return
        self.result = PracticalWork(
            title=title,
            description=self.desc_var.get().strip(),
            max_score=max_score,
        )
        self.destroy()


class AchievementDialog(BaseDialog):
    """Диалог добавления достижения в справочник."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, "Новое достижение", width=460)
        self.title_var = tk.StringVar()
        self.desc_var = tk.StringVar()
        self.bonus_var = tk.StringVar(value="5")

        rows = [
            ("Название достижения *:", self.title_var),
            ("Описание:", self.desc_var),
            ("Бонусные баллы (0–20):", self.bonus_var),
        ]
        for idx, (label, var) in enumerate(rows):
            ttk.Label(self.body, text=label).grid(
                row=idx, column=0, sticky=tk.W, pady=4
            )
            ttk.Entry(self.body, textvariable=var, width=32).grid(
                row=idx, column=1, sticky=tk.EW, pady=4
            )

        self.body.columnconfigure(1, weight=1)
        btns = ttk.Frame(self.body)
        btns.grid(row=3, column=0, columnspan=2, sticky=tk.E, pady=(12, 0))
        ttk.Button(
            btns,
            text="Отмена",
            style="Secondary.TButton",
            command=self.destroy,
        ).pack(side=tk.RIGHT, padx=(8, 0))
        ttk.Button(
            btns,
            text="Добавить",
            style="Accent.TButton",
            command=self._on_save,
        ).pack(side=tk.RIGHT)
        self.finalize_geometry()

    def _on_save(self) -> None:
        title = self.title_var.get().strip()
        if not title:
            messagebox.showwarning("Проверка", "Введите название.")
            return
        try:
            bonus = int(self.bonus_var.get().strip())
        except ValueError:
            messagebox.showwarning("Проверка", "Бонус должен быть числом.")
            return
        if not 0 <= bonus <= 20:
            messagebox.showwarning(
                "Проверка", "Бонусные баллы должны быть от 0 до 20."
            )
            return
        self.result = Achievement(
            title=title,
            description=self.desc_var.get().strip(),
            bonus_points=bonus,
        )
        self.destroy()


class AssignAchievementDialog(BaseDialog):
    """Диалог назначения и снятия достижений выбранного студента."""

    def __init__(
        self,
        parent: tk.Misc,
        student: Student,
        all_achievements: List[Achievement],
        assigned_ids: set,
    ) -> None:
        super().__init__(parent, "Достижения студента", width=460)
        ttk.Label(
            self.body,
            text=f"Студент: {student.full_name}",
            style="Section.TLabel",
        ).pack(anchor=tk.W, pady=(0, 8))

        self._vars = {}
        for ach in all_achievements:
            if ach.id is None:
                continue
            var = tk.BooleanVar(value=ach.id in assigned_ids)
            self._vars[ach.id] = var
            text = f"{ach.title} (+{ach.bonus_points} б.) — {ach.description}"
            ttk.Checkbutton(self.body, text=text, variable=var).pack(
                anchor=tk.W, pady=3
            )

        btns = ttk.Frame(self.body)
        btns.pack(fill=tk.X, pady=(12, 0))
        ttk.Button(
            btns,
            text="Отмена",
            style="Secondary.TButton",
            command=self.destroy,
        ).pack(side=tk.RIGHT, padx=(8, 0))
        ttk.Button(
            btns,
            text="Применить",
            style="Accent.TButton",
            command=self._on_save,
        ).pack(side=tk.RIGHT)
        self.finalize_geometry()

    def _on_save(self) -> None:
        self.result = {
            aid for aid, var in self._vars.items() if var.get()
        }
        self.destroy()
