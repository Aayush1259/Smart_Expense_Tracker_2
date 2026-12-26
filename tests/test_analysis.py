"""Press every analysis button once with sample data. The app shows a message instead of
crashing, so a broken button is only found by looking for that message."""
import logging
from datetime import date, timedelta

import pytest

from expense_tracker import analytics_section
from expense_tracker.analytics_section import AnalyticsFrame
from expense_tracker.import_export import Import
from expense_tracker.main import _generate_sample_dataset_csv

BUTTONS = sorted(name for name in dir(AnalyticsFrame) if name.startswith("show_") and name != "show_analysis")


@pytest.fixture
def frame(fresh_db, tmp_path, monkeypatch, window):
    for name in ("showinfo", "showwarning"):
        monkeypatch.setattr(analytics_section.messagebox, name, lambda *a, **k: None)
    monkeypatch.setattr(analytics_section.filedialog, "askopenfilename", lambda **k: "")
    _generate_sample_dataset_csv(tmp_path / "sample.csv", months=14)
    Import(fresh_db).from_csv(str(tmp_path / "sample.csv"))
    result = AnalyticsFrame(window, fresh_db)
    result.start_date.set_date(date.today() - timedelta(days=450))
    result.errors = []
    monkeypatch.setattr(analytics_section.messagebox, "showerror", lambda title, text: result.errors.append(text))
    yield result
    analytics_section.plt.close("all")


def test_every_button_works(frame, caplog):
    with caplog.at_level(logging.ERROR):
        for name in BUTTONS:
            getattr(frame, name)()
    assert frame.errors == []
    assert [r.getMessage() for r in caplog.records] == []


@pytest.mark.parametrize("kind", ["Weekly", "Monthly", "Yearly"])
def test_bars_can_be_seen(frame, monkeypatch, kind):
    figures = []
    monkeypatch.setattr(frame, "plot_canvas", figures.append)
    frame.analysis_type.set(kind)
    frame.show_analysis()
    assert frame.errors == []
    assert min(bar.get_width() for bar in figures[0].axes[0].patches) >= 0.8


def test_chart_fits_and_is_not_flat(frame):
    window = frame.winfo_toplevel()
    window.geometry("700x700")
    frame.pack(fill="both", expand=True)
    window.attributes("-alpha", 0)  # shown so it has a real size, but see-through
    window.deiconify()
    window.update()
    frame.show_analysis()
    window.update()
    chart = frame.current_canvas.get_tk_widget()
    assert chart.winfo_height() > 400
    assert chart.winfo_width() <= frame.winfo_width()


def test_summary_shows_facts_and_no_score(frame):
    frame.show_financial_health_card()
    window = [w for w in frame.winfo_children() if w.winfo_class() == "Toplevel"][-1]
    words, todo = [], [window]
    while todo:
        widget = todo.pop()
        todo += widget.winfo_children()
        words += [widget["text"]] if widget.winfo_class() == "Label" else []
    assert "Biggest category" in words and "An average month" in words and not any("/100" in w for w in words)
