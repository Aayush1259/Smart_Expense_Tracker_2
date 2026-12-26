"""PDF and HTML reports: a table of the expenses, the total and two charts."""

import base64
import io
import logging
from html import escape
from typing import Dict, Optional

import pandas as pd
from matplotlib.figure import Figure
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .utils import parse_dates

COLUMNS = ["date", "category", "description", "amount"]


def _charts(data: pd.DataFrame) -> list[bytes]:
    """Spending by category and by month, as PNG pictures."""
    by_category = data.groupby("category")["amount"].sum().sort_values()
    by_month = data.groupby(data["date"].dt.strftime("%Y-%m"))["amount"].sum()
    pictures = []
    for title, totals, sideways in (("By category", by_category, True), ("By month", by_month, False)):
        figure = Figure(figsize=(6, 3.4), layout="constrained")
        axes = figure.subplots()
        bars = (axes.barh if sideways else axes.bar)(totals.index, totals.to_numpy(), color="#2340E0")
        if len(totals) <= 12:
            axes.bar_label(bars, fmt="{:,.0f}", padding=3)
        elif not sideways:
            axes.tick_params(axis="x", rotation=90)
        axes.set_title(title)
        axes.spines[["top", "right"]].set_visible(False)
        picture = io.BytesIO()
        figure.savefig(picture, format="png", dpi=150)
        pictures.append(picture.getvalue())
    return pictures


def _prepare(data: pd.DataFrame) -> pd.DataFrame:
    return parse_dates(data, "date").sort_values("date")[COLUMNS].fillna({"description": ""})


def generate_pdf_report(data: pd.DataFrame, filename: str, filters: Optional[Dict] = None) -> bool:
    """Write a PDF report. Returns False when there is nothing to show or the file can't be written."""
    try:
        data = _prepare(data)
        if data.empty:
            return False
        styles = getSampleStyleSheet()
        parts = [Paragraph("Expense Report", styles["Title"])]
        if filters:
            parts.append(Paragraph(escape(", ".join(f"{k}: {v}" for k, v in filters.items())), styles["Normal"]))
        # The built-in PDF fonts have no rupee sign.
        parts.append(Paragraph(f"{len(data)} expenses, Rs {data['amount'].sum():,.2f} in total", styles["Normal"]))
        parts.append(Spacer(1, 12))
        for picture in _charts(data):
            parts.append(Image(io.BytesIO(picture), width=430, height=430 * 3.4 / 6))
        rows = [["Date", "Category", "Description", "Amount (Rs)"]]
        for row in data.itertuples():
            rows.append([f"{row.date:%Y-%m-%d}", row.category, Paragraph(escape(str(row.description)), styles["Normal"]), f"{row.amount:,.2f}"])
        table = Table(rows, colWidths=[70, 85, 280, 85], repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2340E0")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ALIGN", (3, 0), (3, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#C9CEDD")),
        ]))
        parts += [Spacer(1, 12), table]
        SimpleDocTemplate(filename, pagesize=letter).build(parts)
        return True
    except Exception as e:
        logging.error("PDF report error: %s", e)
        return False


def generate_html_report(data: pd.DataFrame, filters: Optional[Dict] = None) -> str:
    """Return one HTML page with everything inside it, so it can be moved or sent."""
    data = _prepare(data)
    if data.empty:
        return "<h2>No data available for the report.</h2>"
    charts = "".join(f'<img alt="" src="data:image/png;base64,{base64.b64encode(p).decode()}">' for p in _charts(data))
    about = f"<p>{escape(', '.join(f'{k}: {v}' for k, v in filters.items()))}</p>" if filters else ""
    table = data.assign(date=data["date"].dt.strftime("%Y-%m-%d"), amount=data["amount"].map("₹{:,.2f}".format))
    table.columns = ["Date", "Category", "Description", "Amount"]
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Expense Report</title>
<style>body{{font:16px system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem}}img{{max-width:48%}}
table{{border-collapse:collapse;width:100%}}th,td{{padding:.4rem;border:0;border-bottom:1px solid #c9cedd;text-align:left}}
th:last-child,td:last-child{{text-align:right}}</style></head>
<body><h1>Expense Report</h1>{about}<p>{len(data)} expenses, ₹{data['amount'].sum():,.2f} in total</p>
{charts}{table.to_html(index=False, border=0)}</body></html>"""
