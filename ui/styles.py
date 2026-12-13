"""Стилизация графического интерфейса ttk."""

from tkinter import ttk

BG_APP = "#F4F6F9"
BG_HEADER = "#1B365D"
BG_CARD = "#FFFFFF"
ACCENT = "#2B579A"
ACCENT_HOVER = "#1E4278"
TEXT_PRIMARY = "#1F2937"
TEXT_MUTED = "#6B7280"
BORDER_COLOR = "#D1D5DB"

ROW_EXCELLENT = "#E8F5E9"
ROW_GOOD = "#EBF3FC"
ROW_SATISFACTORY = "#FFF8E1"
ROW_FAILED = "#FFEBEE"


def configure_styles() -> ttk.Style:
    """Настраивает современную тему оформления виджетов ttk."""
    style = ttk.Style()
    style.theme_use("clam")

    style.configure(
        ".",
        background=BG_APP,
        foreground=TEXT_PRIMARY,
        font=("Segoe UI", 10),
    )
    style.configure("TFrame", background=BG_APP)
    style.configure("Card.TFrame", background=BG_CARD, relief="flat")
    style.configure("Header.TFrame", background=BG_HEADER)

    style.configure(
        "HeaderTitle.TLabel",
        background=BG_HEADER,
        foreground="#FFFFFF",
        font=("Segoe UI", 14, "bold"),
    )
    style.configure(
        "HeaderSub.TLabel",
        background=BG_HEADER,
        foreground="#CBD5E1",
        font=("Segoe UI", 9),
    )
    style.configure(
        "CardTitle.TLabel",
        background=BG_CARD,
        foreground=TEXT_MUTED,
        font=("Segoe UI", 9),
    )
    style.configure(
        "CardValue.TLabel",
        background=BG_CARD,
        foreground=BG_HEADER,
        font=("Segoe UI", 18, "bold"),
    )
    style.configure(
        "Section.TLabel",
        background=BG_APP,
        foreground=BG_HEADER,
        font=("Segoe UI", 11, "bold"),
    )

    style.configure(
        "Accent.TButton",
        background=ACCENT,
        foreground="#FFFFFF",
        font=("Segoe UI", 9, "bold"),
        padding=(12, 6),
        borderwidth=0,
    )
    style.map(
        "Accent.TButton",
        background=[("active", ACCENT_HOVER), ("pressed", BG_HEADER)],
    )

    style.configure(
        "Secondary.TButton",
        background="#E5E7EB",
        foreground=TEXT_PRIMARY,
        font=("Segoe UI", 9),
        padding=(10, 6),
        borderwidth=0,
    )
    style.map(
        "Secondary.TButton",
        background=[("active", "#D1D5DB")],
    )

    style.configure(
        "TNotebook",
        background=BG_APP,
        borderwidth=0,
    )
    style.configure(
        "TNotebook.Tab",
        background="#E5E7EB",
        foreground=TEXT_PRIMARY,
        font=("Segoe UI", 10, "bold"),
        padding=(14, 7),
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", BG_CARD)],
        foreground=[("selected", BG_HEADER)],
    )

    style.configure(
        "Treeview",
        background=BG_CARD,
        fieldbackground=BG_CARD,
        foreground=TEXT_PRIMARY,
        rowheight=28,
        font=("Segoe UI", 9),
        bordercolor=BORDER_COLOR,
    )
    style.configure(
        "Treeview.Heading",
        background=BG_HEADER,
        foreground="#FFFFFF",
        font=("Segoe UI", 9, "bold"),
        padding=(6, 6),
        relief="flat",
    )
    style.map(
        "Treeview.Heading",
        background=[("active", ACCENT)],
    )
    style.map(
        "Treeview",
        background=[("selected", ACCENT)],
        foreground=[("selected", "#FFFFFF")],
    )

    return style
