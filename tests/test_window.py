import tkinter as tk

import pytest

from expense_tracker import analytics_section, entry_section, main


@pytest.fixture
def root(monkeypatch, window):
    for module in (main, entry_section, analytics_section):
        for name in ("showinfo", "showwarning", "showerror"):
            monkeypatch.setattr(module.messagebox, name, lambda *a, **k: None)
    return window


def every(widget):
    for child in widget.winfo_children():
        yield child
        yield from every(child)


def menu(root, title):
    bar = root.nametowidget(root["menu"])
    for i in range(bar.index("end") + 1):
        if bar.type(i) == "cascade" and bar.entrycget(i, "label") == title:
            return bar.nametowidget(bar.entrycget(i, "menu"))


def test_theme_can_be_switched_and_switched_back(root, fresh_db):
    main.build_window(root, fresh_db)
    light = root["background"]
    menu(root, "View").invoke(0)
    root.update()
    assert root["background"] != light
    menu(root, "View").invoke(0)
    root.update()
    assert root["background"] == light


def test_recent_expenses_shows_the_newest(root, fresh_db):
    for day in range(1, 10):
        fresh_db.insert_expense(f"2026-01-0{day}", 100 + day, "Food", f"meal {day}")
    main.build_window(root, fresh_db)
    shown = [w["text"] for w in every(root) if isinstance(w, tk.Label) and "meal" in w["text"]]
    assert [text[-6:] for text in shown] == ["meal 9", "meal 8", "meal 7"]
