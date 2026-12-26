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


def test_quick_add_saves_the_expense(root, fresh_db):
    main.build_window(root, fresh_db)
    main.show_quick_add_dialog(root, fresh_db, next(w for w in every(root) if hasattr(w, "on_change")))
    dialog = next(w for w in root.winfo_children() if isinstance(w, tk.Toplevel) and "Quick Add" in w.title())
    boxes = [w for w in every(dialog) if w.winfo_class() == "TEntry"]
    save = next(w for w in every(dialog) if w.winfo_class() == "Button" and "Save" in w["text"])
    boxes[0].insert(0, "nan")
    save.invoke()
    assert fresh_db.get_expenses() == []
    boxes[0].delete(0, "end")
    boxes[0].insert(0, "12.5")
    boxes[1].insert(0, "Tea")
    save.invoke()
    assert [row[2:] for row in fresh_db.get_expenses()] == [(12.5, "Food", "Tea")]


def test_the_export_button_does_not_write_a_live_formula(root, fresh_db, tmp_path, monkeypatch):
    fresh_db.insert_expense("2026-02-01", 10, "Food", "=1+1")
    main.build_window(root, fresh_db)
    monkeypatch.setattr(entry_section.filedialog, "asksaveasfilename", lambda **k: str(tmp_path / "e.csv"))
    next(w for w in every(root) if hasattr(w, "export_expenses")).export_expenses()
    assert "'=1+1" in (tmp_path / "e.csv").read_text(encoding="utf-8-sig")


def test_the_save_button_fits_in_the_quick_add_window(root, fresh_db):
    main.show_quick_add_dialog(root, fresh_db, None)
    dialog = next(w for w in root.winfo_children() if isinstance(w, tk.Toplevel))
    dialog.attributes("-alpha", 0)  # shown so it has a real size, but see-through
    dialog.deiconify()
    root.update()
    save = next(w for w in every(dialog) if w.winfo_class() == "Button" and "Save" in w["text"])
    assert save.winfo_rooty() + save.winfo_height() <= dialog.winfo_rooty() + dialog.winfo_height()
