"""Главное окно приложения учёта успеваемости студентов (паттерн MVP)."""

import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Dict, List, Optional

from models.entities import StudentSummary
from services.gradebook_service import GradebookService
from services.sorting import SORT_STRATEGIES
from ui.dialogs import (
    AchievementDialog,
    AssignAchievementDialog,
    GradeDialog,
    GroupDialog,
    PracticalWorkDialog,
    StudentDialog,
)
from ui.styles import (
    BG_APP,
    BG_CARD,
    ROW_EXCELLENT,
    ROW_FAILED,
    ROW_GOOD,
    ROW_SATISFACTORY,
    configure_styles,
)


SORT_LABELS = {
    strategy.name: key for key, strategy in SORT_STRATEGIES.items()
}


class GradebookApp:
    """Главное окно и презентер приложения учёта успеваемости."""

    def __init__(self, root: tk.Tk, service: GradebookService) -> None:
        self.root = root
        self.service = service
        self.root.title("Учёт успеваемости студентов по курсу — ИКИТ СФУ")
        self.root.geometry("1220x740")
        self.root.minsize(1020, 620)
        self.root.configure(bg=BG_APP)

        configure_styles()

        self._stream_summaries: Dict[str, StudentSummary] = {}
        self._group_summaries: Dict[str, StudentSummary] = {}

        self.stream_year_var = tk.StringVar(value="Все потоки")
        self.stream_sort_var = tk.StringVar(value="По ФИО")
        self.stream_desc_var = tk.BooleanVar(value=False)
        self.stream_search_var = tk.StringVar()

        self.group_select_var = tk.StringVar()
        self.group_sort_var = tk.StringVar(value="По ФИО")
        self.group_desc_var = tk.BooleanVar(value=False)
        self.group_search_var = tk.StringVar()

        self.detail_var = tk.StringVar(
            value="Выберите студента в таблице для просмотра деталей."
        )
        self.status_var = tk.StringVar()

        self._build_header()
        self._build_notebook()
        self._build_status_bar()
        self.refresh_all()

    # ------------------------------------------------------------------
    # Построение интерфейса
    # ------------------------------------------------------------------

    def _build_header(self) -> None:
        header = ttk.Frame(self.root, style="Header.TFrame", padding=(18, 12))
        header.pack(fill=tk.X)

        left = ttk.Frame(header, style="Header.TFrame")
        left.pack(side=tk.LEFT)
        ttk.Label(
            left,
            text="Учёт успеваемости студентов по курсу",
            style="HeaderTitle.TLabel",
        ).pack(anchor=tk.W)
        ttk.Label(
            left,
            text="100-балльная шкала · Авторасчёт среднего балла · SQLite",
            style="HeaderSub.TLabel",
        ).pack(anchor=tk.W)

        actions = ttk.Frame(header, style="Header.TFrame")
        actions.pack(side=tk.RIGHT)
        ttk.Button(
            actions,
            text="+ Студент",
            style="Accent.TButton",
            command=self.on_add_student,
        ).pack(side=tk.LEFT, padx=4)
        ttk.Button(
            actions,
            text="Выставить оценку",
            style="Accent.TButton",
            command=self.on_set_grade,
        ).pack(side=tk.LEFT, padx=4)
        ttk.Button(
            actions,
            text="Достижения студента",
            style="Secondary.TButton",
            command=self.on_assign_achievements,
        ).pack(side=tk.LEFT, padx=4)
        ttk.Button(
            actions,
            text="Экспорт CSV",
            style="Secondary.TButton",
            command=self.on_export_csv,
        ).pack(side=tk.LEFT, padx=(4, 0))

    def _build_notebook(self) -> None:
        container = ttk.Frame(self.root, padding=(14, 10, 14, 6))
        container.pack(fill=tk.BOTH, expand=True)

        self.notebook = ttk.Notebook(container)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self.tab_stream = ttk.Frame(self.notebook, padding=10)
        self.tab_groups = ttk.Frame(self.notebook, padding=10)
        self.tab_works = ttk.Frame(self.notebook, padding=10)
        self.tab_achievements = ttk.Frame(self.notebook, padding=10)
        self.tab_stats = ttk.Frame(self.notebook, padding=10)

        self.notebook.add(self.tab_stream, text="  Общий поток  ")
        self.notebook.add(self.tab_groups, text="  Таблицы групп  ")
        self.notebook.add(self.tab_works, text="  Практические работы  ")
        self.notebook.add(self.tab_achievements, text="  Достижения  ")
        self.notebook.add(self.tab_stats, text="  Статистика  ")

        self._build_stream_tab()
        self._build_groups_tab()
        self._build_works_tab()
        self._build_achievements_tab()
        self._build_stats_tab()

    def _build_stream_tab(self) -> None:
        bar = ttk.Frame(self.tab_stream)
        bar.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(bar, text="Поток:").pack(side=tk.LEFT, padx=(0, 4))
        self.stream_year_cb = ttk.Combobox(
            bar,
            textvariable=self.stream_year_var,
            state="readonly",
            width=14,
        )
        self.stream_year_cb.pack(side=tk.LEFT, padx=(0, 12))
        self.stream_year_cb.bind(
            "<<ComboboxSelected>>", lambda _e: self.refresh_stream_table()
        )

        ttk.Label(bar, text="Сортировка:").pack(side=tk.LEFT, padx=(0, 4))
        sort_cb = ttk.Combobox(
            bar,
            textvariable=self.stream_sort_var,
            values=list(SORT_LABELS.keys()),
            state="readonly",
            width=24,
        )
        sort_cb.pack(side=tk.LEFT, padx=(0, 8))
        sort_cb.bind(
            "<<ComboboxSelected>>", lambda _e: self.refresh_stream_table()
        )

        ttk.Checkbutton(
            bar,
            text="По убыванию",
            variable=self.stream_desc_var,
            command=self.refresh_stream_table,
        ).pack(side=tk.LEFT, padx=(0, 14))

        ttk.Label(bar, text="Поиск по ФИО:").pack(side=tk.LEFT, padx=(0, 4))
        search_entry = ttk.Entry(
            bar, textvariable=self.stream_search_var, width=22
        )
        search_entry.pack(side=tk.LEFT)
        search_entry.bind(
            "<KeyRelease>", lambda _e: self.refresh_stream_table()
        )

        ttk.Button(
            bar,
            text="Удалить",
            style="Secondary.TButton",
            command=self.on_delete_student,
        ).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(
            bar,
            text="Изменить",
            style="Secondary.TButton",
            command=self.on_edit_student,
        ).pack(side=tk.RIGHT)

        table_frame = ttk.Frame(self.tab_stream)
        table_frame.pack(fill=tk.BOTH, expand=True)

        self.stream_tree = self._create_grade_treeview(table_frame)
        self.stream_tree.bind(
            "<<TreeviewSelect>>",
            lambda _e: self._update_detail_from_tree(
                self.stream_tree, self._stream_summaries
            ),
        )
        self.stream_tree.bind(
            "<Double-1>", lambda _e: self.on_set_grade()
        )

        detail_card = ttk.Frame(
            self.tab_stream, style="Card.TFrame", padding=(12, 8)
        )
        detail_card.pack(fill=tk.X, pady=(8, 0))
        ttk.Label(
            detail_card,
            textvariable=self.detail_var,
            background=BG_CARD,
            font=("Segoe UI", 9),
        ).pack(anchor=tk.W)

    def _build_groups_tab(self) -> None:
        bar = ttk.Frame(self.tab_groups)
        bar.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(bar, text="Группа:").pack(side=tk.LEFT, padx=(0, 4))
        self.group_cb = ttk.Combobox(
            bar,
            textvariable=self.group_select_var,
            state="readonly",
            width=22,
        )
        self.group_cb.pack(side=tk.LEFT, padx=(0, 12))
        self.group_cb.bind(
            "<<ComboboxSelected>>", lambda _e: self.refresh_group_table()
        )

        ttk.Label(bar, text="Сортировка:").pack(side=tk.LEFT, padx=(0, 4))
        sort_cb = ttk.Combobox(
            bar,
            textvariable=self.group_sort_var,
            values=list(SORT_LABELS.keys()),
            state="readonly",
            width=22,
        )
        sort_cb.pack(side=tk.LEFT, padx=(0, 8))
        sort_cb.bind(
            "<<ComboboxSelected>>", lambda _e: self.refresh_group_table()
        )

        ttk.Checkbutton(
            bar,
            text="По убыванию",
            variable=self.group_desc_var,
            command=self.refresh_group_table,
        ).pack(side=tk.LEFT, padx=(0, 12))

        ttk.Label(bar, text="Поиск:").pack(side=tk.LEFT, padx=(0, 4))
        g_search = ttk.Entry(
            bar, textvariable=self.group_search_var, width=18
        )
        g_search.pack(side=tk.LEFT)
        g_search.bind("<KeyRelease>", lambda _e: self.refresh_group_table())

        ttk.Button(
            bar,
            text="Удалить группу",
            style="Secondary.TButton",
            command=self.on_delete_group,
        ).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(
            bar,
            text="+ Новая группа",
            style="Accent.TButton",
            command=self.on_add_group,
        ).pack(side=tk.RIGHT)

        table_frame = ttk.Frame(self.tab_groups)
        table_frame.pack(fill=tk.BOTH, expand=True)

        self.group_tree = self._create_grade_treeview(table_frame)
        self.group_tree.bind(
            "<Double-1>", lambda _e: self.on_set_grade()
        )

    def _build_works_tab(self) -> None:
        bar = ttk.Frame(self.tab_works)
        bar.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(
            bar,
            text="Практические работы учебного курса",
            style="Section.TLabel",
        ).pack(side=tk.LEFT)
        ttk.Button(
            bar,
            text="Удалить работу",
            style="Secondary.TButton",
            command=self.on_delete_work,
        ).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(
            bar,
            text="+ Добавить работу",
            style="Accent.TButton",
            command=self.on_add_work,
        ).pack(side=tk.RIGHT)

        cols = ("id", "title", "description", "max_score")
        self.works_tree = ttk.Treeview(
            self.tab_works, columns=cols, show="headings"
        )
        headers = [
            ("id", "№", 60, tk.CENTER),
            ("title", "Название", 180, tk.W),
            ("description", "Описание практической работы", 620, tk.W),
            ("max_score", "Макс. балл", 110, tk.CENTER),
        ]
        for cid, text, width, anchor in headers:
            self.works_tree.heading(cid, text=text)
            self.works_tree.column(cid, width=width, anchor=anchor)
        self.works_tree.pack(fill=tk.BOTH, expand=True)

    def _build_achievements_tab(self) -> None:
        bar = ttk.Frame(self.tab_achievements)
        bar.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(
            bar,
            text="Справочник достижений студентов",
            style="Section.TLabel",
        ).pack(side=tk.LEFT)
        ttk.Button(
            bar,
            text="Удалить достижение",
            style="Secondary.TButton",
            command=self.on_delete_achievement,
        ).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(
            bar,
            text="+ Добавить достижение",
            style="Accent.TButton",
            command=self.on_add_achievement,
        ).pack(side=tk.RIGHT)

        cols = ("id", "title", "description", "bonus")
        self.ach_tree = ttk.Treeview(
            self.tab_achievements, columns=cols, show="headings"
        )
        headers = [
            ("id", "№", 60, tk.CENTER),
            ("title", "Достижение", 220, tk.W),
            ("description", "Критерий получения", 560, tk.W),
            ("bonus", "Бонусные баллы", 130, tk.CENTER),
        ]
        for cid, text, width, anchor in headers:
            self.ach_tree.heading(cid, text=text)
            self.ach_tree.column(cid, width=width, anchor=anchor)
        self.ach_tree.pack(fill=tk.BOTH, expand=True)

    def _build_stats_tab(self) -> None:
        cards_row = ttk.Frame(self.tab_stats)
        cards_row.pack(fill=tk.X, pady=(0, 12))

        self.stat_labels: Dict[str, ttk.Label] = {}
        card_defs = [
            ("total_students", "Всего студентов"),
            ("mean_average", "Средний балл (текущий)"),
            ("mean_result", "Средний итог курса"),
            ("completion_pct", "Выполнение ПР (%)"),
            ("excellent", "Отлично (85–100)"),
            ("good", "Хорошо (70–84)"),
        ]
        for idx, (key, title) in enumerate(card_defs):
            card = ttk.Frame(cards_row, style="Card.TFrame", padding=14)
            card.grid(row=0, column=idx, sticky=tk.NSEW, padx=5)
            cards_row.columnconfigure(idx, weight=1)
            ttk.Label(card, text=title, style="CardTitle.TLabel").pack(
                anchor=tk.W
            )
            val_lbl = ttk.Label(card, text="0", style="CardValue.TLabel")
            val_lbl.pack(anchor=tk.W, pady=(4, 0))
            self.stat_labels[key] = val_lbl

        ttk.Label(
            self.tab_stats,
            text="Сводка по учебным группам",
            style="Section.TLabel",
        ).pack(anchor=tk.W, pady=(6, 6))

        cols = (
            "group",
            "year",
            "count",
            "mean_avg",
            "mean_res",
            "completion",
            "excellent",
            "good",
            "sat",
            "fail",
        )
        self.stats_tree = ttk.Treeview(
            self.tab_stats, columns=cols, show="headings"
        )
        headers = [
            ("group", "Группа", 170, tk.W),
            ("year", "Поток", 75, tk.CENTER),
            ("count", "Студентов", 90, tk.CENTER),
            ("mean_avg", "Ср. балл", 95, tk.CENTER),
            ("mean_res", "Итог курса", 95, tk.CENTER),
            ("completion", "Сдано ПР %", 105, tk.CENTER),
            ("excellent", "Отлично", 85, tk.CENTER),
            ("good", "Хорошо", 85, tk.CENTER),
            ("sat", "Удовл.", 85, tk.CENTER),
            ("fail", "Не зачтено", 95, tk.CENTER),
        ]
        for cid, text, width, anchor in headers:
            self.stats_tree.heading(cid, text=text)
            self.stats_tree.column(cid, width=width, anchor=anchor)
        self.stats_tree.pack(fill=tk.BOTH, expand=True)

    def _build_status_bar(self) -> None:
        bar = ttk.Frame(self.root, padding=(14, 4))
        bar.pack(fill=tk.X, side=tk.BOTTOM)
        ttk.Label(
            bar, textvariable=self.status_var, font=("Segoe UI", 9)
        ).pack(side=tk.LEFT)

    def _create_grade_treeview(self, parent: ttk.Frame) -> ttk.Treeview:
        tree = ttk.Treeview(parent, show="headings", selectmode="browse")
        y_scroll = ttk.Scrollbar(
            parent, orient=tk.VERTICAL, command=tree.yview
        )
        x_scroll = ttk.Scrollbar(
            parent, orient=tk.HORIZONTAL, command=tree.xview
        )
        tree.configure(
            yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set
        )
        tree.grid(row=0, column=0, sticky=tk.NSEW)
        y_scroll.grid(row=0, column=1, sticky=tk.NS)
        x_scroll.grid(row=1, column=0, sticky=tk.EW)
        parent.rowconfigure(0, weight=1)
        parent.columnconfigure(0, weight=1)

        tree.tag_configure("Отлично", background=ROW_EXCELLENT)
        tree.tag_configure("Хорошо", background=ROW_GOOD)
        tree.tag_configure("Удовлетворительно", background=ROW_SATISFACTORY)
        tree.tag_configure("Не зачтено", background=ROW_FAILED)
        return tree

    # ------------------------------------------------------------------
    # Обновление данных таблиц
    # ------------------------------------------------------------------

    def refresh_all(self) -> None:
        """Полностью синхронизирует интерфейс с базой данных."""
        years = self.service.repository.get_enrollment_years()
        year_opts = ["Все потоки"] + [f"Поток {y}" for y in years]
        self.stream_year_cb["values"] = year_opts
        if self.stream_year_var.get() not in year_opts:
            self.stream_year_var.set("Все потоки")

        groups = self.service.repository.get_all_groups()
        group_opts = [g.display_name for g in groups]
        self.group_cb["values"] = group_opts
        if group_opts and self.group_select_var.get() not in group_opts:
            self.group_select_var.set(group_opts[0])
        elif not group_opts:
            self.group_select_var.set("")

        self.refresh_stream_table()
        self.refresh_group_table()
        self.refresh_works_table()
        self.refresh_achievements_table()
        self.refresh_statistics()

        all_students = self.service.repository.get_students()
        all_works = self.service.repository.get_all_practical_works()
        self.status_var.set(
            f"Групп: {len(groups)} · Студентов: {len(all_students)} · "
            f"Практических работ: {len(all_works)} · "
            "Двойной клик по строке открывает окно выставления оценки"
        )

    def _populate_grade_tree(
        self,
        tree: ttk.Treeview,
        summaries: List[StudentSummary],
        store: Dict[str, StudentSummary],
        show_group: bool,
    ) -> None:
        works = self.service.repository.get_all_practical_works()
        cols = ["fio"]
        if show_group:
            cols.append("group")
        cols.append("form")
        work_cols = [f"w_{w.id}" for w in works]
        cols.extend(work_cols)
        cols.extend(["avg", "ach", "result", "label"])

        tree["columns"] = cols
        tree.heading("fio", text="ФИО студента")
        tree.column("fio", width=220, anchor=tk.W)
        if show_group:
            tree.heading("group", text="Группа")
            tree.column("group", width=130, anchor=tk.CENTER)
        tree.heading("form", text="Форма")
        tree.column("form", width=95, anchor=tk.CENTER)

        for w, col in zip(works, work_cols):
            tree.heading(col, text=w.title)
            tree.column(col, width=70, anchor=tk.CENTER)

        tree.heading("avg", text="Ср. балл")
        tree.column("avg", width=80, anchor=tk.CENTER)
        tree.heading("ach", text="Достиж.")
        tree.column("ach", width=72, anchor=tk.CENTER)
        tree.heading("result", text="Итог курса")
        tree.column("result", width=85, anchor=tk.CENTER)
        tree.heading("label", text="Оценка")
        tree.column("label", width=125, anchor=tk.CENTER)

        tree.delete(*tree.get_children())
        store.clear()

        for item in summaries:
            vals: List[object] = [item.student.full_name]
            if show_group:
                vals.append(item.group.display_name)
            vals.append(item.student.study_form)
            for w in works:
                grade = (
                    item.grades_by_work.get(w.id)
                    if w.id is not None
                    else None
                )
                vals.append(str(grade.score) if grade is not None else "—")
            vals.extend(
                [
                    f"{item.average_score:.1f}",
                    str(item.achievements_count),
                    f"{item.course_result:.1f}",
                    item.course_label,
                ]
            )
            iid = tree.insert(
                "", tk.END, values=vals, tags=(item.course_label,)
            )
            store[iid] = item

    def refresh_stream_table(self) -> None:
        """Перерисовывает общую таблицу потока."""
        year_sel = self.stream_year_var.get()
        year = (
            int(year_sel.replace("Поток ", ""))
            if year_sel.startswith("Поток ")
            else None
        )
        sort_key = SORT_LABELS.get(self.stream_sort_var.get(), "full_name")
        summaries = self.service.get_summaries(
            enrollment_year=year,
            sort_key=sort_key,
            descending=self.stream_desc_var.get(),
            search_query=self.stream_search_var.get(),
        )
        self._populate_grade_tree(
            self.stream_tree, summaries, self._stream_summaries, True
        )

    def refresh_group_table(self) -> None:
        """Перерисовывает таблицу выбранной учебной группы."""
        groups = self.service.repository.get_all_groups()
        selected = next(
            (
                g
                for g in groups
                if g.display_name == self.group_select_var.get()
            ),
            None,
        )
        if selected is None or selected.id is None:
            self.group_tree.delete(*self.group_tree.get_children())
            self._group_summaries.clear()
            return
        sort_key = SORT_LABELS.get(self.group_sort_var.get(), "full_name")
        summaries = self.service.get_summaries(
            group_id=selected.id,
            sort_key=sort_key,
            descending=self.group_desc_var.get(),
            search_query=self.group_search_var.get(),
        )
        self._populate_grade_tree(
            self.group_tree, summaries, self._group_summaries, False
        )

    def refresh_works_table(self) -> None:
        """Обновляет таблицу практических работ."""
        self.works_tree.delete(*self.works_tree.get_children())
        for idx, w in enumerate(
            self.service.repository.get_all_practical_works(), start=1
        ):
            self.works_tree.insert(
                "",
                tk.END,
                iid=str(w.id),
                values=(idx, w.title, w.description, w.max_score),
            )

    def refresh_achievements_table(self) -> None:
        """Обновляет таблицу достижений."""
        self.ach_tree.delete(*self.ach_tree.get_children())
        for idx, ach in enumerate(
            self.service.repository.get_all_achievements(), start=1
        ):
            self.ach_tree.insert(
                "",
                tk.END,
                iid=str(ach.id),
                values=(
                    idx,
                    ach.title,
                    ach.description,
                    f"+{ach.bonus_points}",
                ),
            )

    def refresh_statistics(self) -> None:
        """Обновляет KPI-карточки и таблицу статистики по группам."""
        works = self.service.repository.get_all_practical_works()
        all_summaries = self.service.get_summaries()
        stats = self.service.compute_statistics(all_summaries, works)

        self.stat_labels["total_students"].config(
            text=str(stats["total_students"])
        )
        self.stat_labels["mean_average"].config(
            text=f"{stats['mean_average']:.1f}"
        )
        self.stat_labels["mean_result"].config(
            text=f"{stats['mean_result']:.1f}"
        )
        self.stat_labels["completion_pct"].config(
            text=f"{stats['completion_pct']:.1f}%"
        )
        self.stat_labels["excellent"].config(text=str(stats["excellent"]))
        self.stat_labels["good"].config(text=str(stats["good"]))

        self.stats_tree.delete(*self.stats_tree.get_children())
        for grp in self.service.repository.get_all_groups():
            if grp.id is None:
                continue
            g_sum = self.service.get_summaries(group_id=grp.id)
            gs = self.service.compute_statistics(g_sum, works)
            self.stats_tree.insert(
                "",
                tk.END,
                values=(
                    grp.display_name,
                    grp.enrollment_year,
                    gs["total_students"],
                    f"{gs['mean_average']:.1f}",
                    f"{gs['mean_result']:.1f}",
                    f"{gs['completion_pct']:.1f}%",
                    gs["excellent"],
                    gs["good"],
                    gs["satisfactory"],
                    gs["failed"],
                ),
            )

    # ------------------------------------------------------------------
    # Обработчики пользовательских действий
    # ------------------------------------------------------------------

    def _get_selected_summary(self) -> Optional[StudentSummary]:
        tab = self.notebook.index(self.notebook.select())
        if tab == 1:
            sel = self.group_tree.selection()
            return self._group_summaries.get(sel[0]) if sel else None
        sel = self.stream_tree.selection()
        return self._stream_summaries.get(sel[0]) if sel else None

    def _update_detail_from_tree(
        self, tree: ttk.Treeview, store: Dict[str, StudentSummary]
    ) -> None:
        sel = tree.selection()
        if not sel or sel[0] not in store:
            return
        item = store[sel[0]]
        ach_text = (
            ", ".join(a.title for a in item.achievements)
            if item.achievements
            else "нет"
        )
        self.detail_var.set(
            f"{item.student.full_name} ({item.group.display_name})  |  "
            f"ВК: {item.student.vk_url or '—'}  |  "
            f"Git: {item.student.git_url or '—'}  |  "
            f"Достижения: {ach_text}"
        )

    def on_add_student(self) -> None:
        """Открывает диалог добавления нового студента."""
        groups = self.service.repository.get_all_groups()
        if not groups:
            messagebox.showinfo(
                "Нет групп", "Сначала создайте хотя бы одну учебную группу."
            )
            return
        dlg = StudentDialog(self.root, groups)
        self.root.wait_window(dlg)
        if dlg.result is not None:
            self.service.repository.add_student(dlg.result)  # type: ignore
            self.refresh_all()

    def on_edit_student(self) -> None:
        """Редактирует карточку выбранного студента."""
        summary = self._get_selected_summary()
        if summary is None:
            messagebox.showinfo("Выбор", "Выберите студента в таблице.")
            return
        groups = self.service.repository.get_all_groups()
        dlg = StudentDialog(self.root, groups, student=summary.student)
        self.root.wait_window(dlg)
        if dlg.result is not None:
            self.service.repository.update_student(dlg.result)  # type: ignore
            self.refresh_all()

    def on_delete_student(self) -> None:
        """Удаляет выбранного студента после подтверждения."""
        summary = self._get_selected_summary()
        if summary is None or summary.student.id is None:
            messagebox.showinfo("Выбор", "Выберите студента в таблице.")
            return
        if messagebox.askyesno(
            "Удаление",
            f"Удалить студента {summary.student.full_name} и все его оценки?",
        ):
            self.service.repository.delete_student(summary.student.id)
            self.refresh_all()

    def on_set_grade(self) -> None:
        """Выставляет или редактирует оценку выбранного студента."""
        summary = self._get_selected_summary()
        if summary is None or summary.student.id is None:
            messagebox.showinfo(
                "Выбор", "Выберите студента в таблице для выставления оценки."
            )
            return
        works = self.service.repository.get_all_practical_works()
        if not works:
            messagebox.showinfo(
                "Нет работ", "Добавьте хотя бы одну практическую работу."
            )
            return
        dlg = GradeDialog(
            self.root,
            summary.student,
            works,
            summary.grades_by_work,
            on_delete=self.service.repository.delete_grade,
        )
        self.root.wait_window(dlg)
        if dlg.result == "deleted":
            self.refresh_all()
        elif isinstance(dlg.result, tuple):
            work_id, score, dt = dlg.result
            try:
                self.service.set_grade(summary.student.id, work_id, score, dt)
            except ValueError as err:
                messagebox.showerror("Ошибка ввода", str(err))
                return
            self.refresh_all()

    def on_assign_achievements(self) -> None:
        """Открывает диалог назначения достижений студенту."""
        summary = self._get_selected_summary()
        if summary is None or summary.student.id is None:
            messagebox.showinfo("Выбор", "Выберите студента в таблице.")
            return
        all_ach = self.service.repository.get_all_achievements()
        assigned = {a.id for a in summary.achievements if a.id is not None}
        dlg = AssignAchievementDialog(
            self.root, summary.student, all_ach, assigned
        )
        self.root.wait_window(dlg)
        if isinstance(dlg.result, set):
            for ach in all_ach:
                if ach.id is None:
                    continue
                if ach.id in dlg.result and ach.id not in assigned:
                    self.service.repository.assign_achievement(
                        summary.student.id, ach.id
                    )
                elif ach.id not in dlg.result and ach.id in assigned:
                    self.service.repository.revoke_achievement(
                        summary.student.id, ach.id
                    )
            self.refresh_all()

    def on_add_group(self) -> None:
        """Добавляет новую учебную группу."""
        dlg = GroupDialog(self.root)
        self.root.wait_window(dlg)
        if dlg.result is not None:
            try:
                self.service.repository.add_group(dlg.result)  # type: ignore
            except sqlite3.IntegrityError:
                messagebox.showerror(
                    "Дубликат", "Такая группа и подгруппа уже существуют."
                )
                return
            self.refresh_all()

    def on_delete_group(self) -> None:
        """Удаляет выбранную учебную группу."""
        groups = self.service.repository.get_all_groups()
        selected = next(
            (
                g
                for g in groups
                if g.display_name == self.group_select_var.get()
            ),
            None,
        )
        if selected is None or selected.id is None:
            return
        if messagebox.askyesno(
            "Удаление группы",
            f"Удалить группу {selected.display_name} и всех её студентов?",
        ):
            self.service.repository.delete_group(selected.id)
            self.refresh_all()

    def on_add_work(self) -> None:
        """Добавляет новую практическую работу."""
        dlg = PracticalWorkDialog(self.root)
        self.root.wait_window(dlg)
        if dlg.result is not None:
            try:
                self.service.repository.add_practical_work(
                    dlg.result  # type: ignore
                )
            except sqlite3.IntegrityError:
                messagebox.showerror(
                    "Дубликат", "Работа с таким названием уже существует."
                )
                return
            self.refresh_all()

    def on_delete_work(self) -> None:
        """Удаляет выбранную практическую работу."""
        sel = self.works_tree.selection()
        if not sel:
            messagebox.showinfo("Выбор", "Выберите работу в списке.")
            return
        if messagebox.askyesno(
            "Удаление", "Удалить выбранную практическую работу и её оценки?"
        ):
            self.service.repository.delete_practical_work(int(sel[0]))
            self.refresh_all()

    def on_add_achievement(self) -> None:
        """Добавляет новое достижение в справочник."""
        dlg = AchievementDialog(self.root)
        self.root.wait_window(dlg)
        if dlg.result is not None:
            try:
                self.service.repository.add_achievement(
                    dlg.result  # type: ignore
                )
            except sqlite3.IntegrityError:
                messagebox.showerror(
                    "Дубликат", "Достижение с таким названием уже существует."
                )
                return
            self.refresh_all()

    def on_delete_achievement(self) -> None:
        """Удаляет выбранное достижение."""
        sel = self.ach_tree.selection()
        if not sel:
            messagebox.showinfo("Выбор", "Выберите достижение в списке.")
            return
        if messagebox.askyesno("Удаление", "Удалить выбранное достижение?"):
            self.service.repository.delete_achievement(int(sel[0]))
            self.refresh_all()

    def on_export_csv(self) -> None:
        """Экспортирует текущую таблицу потока в CSV-файл."""
        path = filedialog.asksaveasfilename(
            title="Экспорт таблицы успеваемости",
            defaultextension=".csv",
            filetypes=[("CSV файлы (Excel)", "*.csv")],
            initialfile="gradebook_export.csv",
        )
        if not path:
            return
        works = self.service.repository.get_all_practical_works()
        summaries = list(self._stream_summaries.values())
        self.service.export_to_csv(path, summaries, works)
        messagebox.showinfo("Экспорт завершён", f"Файл сохранён:\n{path}")
