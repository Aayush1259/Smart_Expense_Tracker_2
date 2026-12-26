import pandas as pd
import pytest

from expense_tracker import report

COLUMNS = ["id", "date", "amount", "category", "description"]


@pytest.fixture
def data():
    rows = [(1, "2026-11-01", 50.0, "Food", "coffee"), (2, "2026-11-01", 50.0, "Food", "coffee"), (3, "2026-12-02", 70.0, "Transport", "<b>bus</b> & train")]
    return pd.DataFrame(rows, columns=COLUMNS)


def test_charts_show_the_real_totals(data, monkeypatch):
    seen = []
    draw = report.Figure.savefig
    monkeypatch.setattr(report.Figure, "savefig", lambda self, *a, **k: (seen.append([max(p.get_width() if self.axes[0].get_title() == "By category" else 0, p.get_height()) for p in self.axes[0].patches]), draw(self, *a, **k)))
    report._charts(report._prepare(data))
    assert seen == [[70, 100], [100, 70]]


def test_html_report_is_complete_and_safe(data):
    page = report.generate_html_report(data)
    assert page.count("coffee") == 2 and "₹170.00 in total" in page
    assert "<b>bus" not in page and "&lt;b&gt;bus" in page
    assert page.count("data:image/png") == 2 and "http" not in page


def test_pdf_report_leaves_no_other_files(data, tmp_path):
    data = pd.concat([data] * 60)
    assert report.generate_pdf_report(data, str(tmp_path / "r.pdf"))
    assert [p.name for p in tmp_path.iterdir()] == ["r.pdf"]
    assert (tmp_path / "r.pdf").read_bytes().startswith(b"%PDF")
    assert not report.generate_pdf_report(data.iloc[:0], str(tmp_path / "e.pdf"))
