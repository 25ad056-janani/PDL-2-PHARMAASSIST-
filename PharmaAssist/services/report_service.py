"""Report data and CSV / PDF generation (built in memory, nothing written to disk).

Adherence and inventory rows can be replaced by a teammate's module:
    app.extensions["report_providers"]["adherence"] = my_function
my_function(patient_id) must return a list of dicts using the column names in REPORTS.
The inventory provider takes no arguments.
"""
import csv
import io
from datetime import datetime
from xml.sax.saxutils import escape

from flask import current_app
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle

from database import query_all
from services import data_access

REPORTS = {
    "patients": ("Patient Report", ["patient_code", "full_name", "date_of_birth", "gender",
                                    "phone", "email", "allergies"]),
    "medicines": ("Medicine Report", ["name", "generic_name", "strength", "form",
                                      "manufacturer", "unit_price"]),
    "adherence": ("Adherence Report", ["patient_name", "record_date", "scheduled_doses",
                                       "taken_doses"]),
    "inventory": ("Inventory Report", ["medicine_name", "strength", "batch_number", "quantity",
                                       "reorder_level", "expiry_date"]),
}


def rows_for(kind, patient_id=None):
    providers = current_app.extensions["report_providers"]
    if kind == "patients":
        return query_all("SELECT * FROM patients WHERE (? IS NULL OR id = ?) ORDER BY patient_code",
                         (patient_id, patient_id))
    if kind == "medicines":
        return query_all("SELECT * FROM medicines ORDER BY name, id")
    if kind == "adherence":
        return providers.get("adherence", data_access.get_adherence_records)(patient_id)
    return providers.get("inventory", data_access.get_inventory)()


def _cell(value):
    return "" if value is None else str(value)


def _csv_safe(value):
    text = _cell(value)
    # Stop spreadsheet programs running user text as a formula.
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


def to_csv(columns, rows):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(columns)
    writer.writerows([[_csv_safe(row.get(c)) for c in columns] for row in rows])
    return output.getvalue().encode("utf-8-sig")   # BOM so Excel reads UTF-8


def to_pdf(title, columns, rows):
    buffer = io.BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=landscape(A4), title=title)
    styles = getSampleStyleSheet()
    cell = styles["BodyText"]
    cell.fontSize, cell.leading, cell.wordWrap = 8, 10, "CJK"
    story = [Paragraph(escape(title), styles["Title"]),
             Paragraph(f"Generated {datetime.now():%Y-%m-%d %H:%M}. Fictional data only.",
                       styles["Normal"])]
    data = [[c.replace("_", " ").title() for c in columns]]
    data += [[Paragraph(escape(_cell(row.get(c))), cell) for c in columns] for row in rows]
    table = Table(data, repeatRows=1, colWidths=[document.width / len(columns)] * len(columns))
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(table)
    if not rows:
        story.append(Paragraph("No records.", styles["Normal"]))
    document.build(story)
    return buffer.getvalue()
