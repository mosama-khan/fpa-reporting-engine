import io
import re
from datetime import datetime

import openpyxl
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font
from openpyxl.workbook.properties import CalcProperties

from src.forecast_calculator import ASSUMPTION_ORDER, get_assumptions

REPORT_ORDER = [
    "Revenue", "Cost of Sales", "Gross Profit", None,
    "Research & Development Expenses", "Selling & General Administrative Expenses",
    "Other Operating Income", "Other Operating Expenses",
    "Income from Equity Method Investments", "Operating Income", None,
    "Interest Income", "Interest Expenses", "Other Financial Income/(Expenses)",
    "Income Before Tax", None,
    "Income Tax Expenses", "Net Income (Continuing Operations)",
    "Income from Discontinued Operations", "Net Income"
]

SUBTOTALS = ["Gross Profit", "Operating Income", "Income Before Tax",
             "Net Income (Continuing Operations)", "Net Income"]

ACCT_FORMAT = "#,##0;(#,##0)"
PCT_FORMAT = "0.0%"

COMMENT_AUTHOR = "FP&A Reporting Engine"
DISCONTINUED_NOTE = ("Note: One-time gain from Innomotics sale. "
                     "Variance % not meaningful for comparison.")
PREPARED_BY = ("Prepared by Mohammad Osama Khan | All figures in € millions unless "
               "stated | These analysis are based on Siemens AG Consolidated Financial "
               "Statements FY2025.")


def _layout(start_row):
    """Map each line item to its row, honouring the blank spacer rows."""
    rows = {}
    row_num = start_row
    for item in REPORT_ORDER:
        if item is None:
            row_num += 1
            continue
        rows[item] = row_num
        row_num += 1
    return rows


def _subtotal_formula(item, col, rows):
    """Live Excel formula for a subtotal, in column `col` of the given layout."""
    r = rows
    if item == "Gross Profit":
        return f"={col}{r['Revenue']}+{col}{r['Cost of Sales']}"
    if item == "Operating Income":
        return (f"=SUM({col}{r['Gross Profit']},"
                f"{col}{r['Research & Development Expenses']}:"
                f"{col}{r['Income from Equity Method Investments']})")
    if item == "Income Before Tax":
        return (f"=SUM({col}{r['Operating Income']},"
                f"{col}{r['Interest Income']}:"
                f"{col}{r['Other Financial Income/(Expenses)']})")
    if item == "Net Income (Continuing Operations)":
        return f"={col}{r['Income Before Tax']}+{col}{r['Income Tax Expenses']}"
    if item == "Net Income":
        return (f"={col}{r['Net Income (Continuing Operations)']}"
                f"+{col}{r['Income from Discontinued Operations']}")
    raise ValueError(f"Not a subtotal: {item}")


def _set_widths(ws, widths):
    for col_letter, width in widths.items():
        ws.column_dimensions[col_letter].width = width


def _build_budget_vs_actual(wb, variance_results):
    ws = wb.create_sheet("Budget vs Actual")

    ws["A1"] = "Siemens AG - Budget vs Actual Analysis FY2025"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = "(in € millions)"
    ws["A3"] = "For this specific analysis, FY2024 is chosen as a target budget for FY2025."

    headers = ["Line Item", "Budget (FY2024)", "Actual (FY2025)", "Variance", "Variance %"]
    for col_num, header in enumerate(headers, start=1):
        cell = ws.cell(row=5, column=col_num, value=header)
        cell.font = Font(bold=True)

    rows = _layout(start_row=7)

    for item, row_num in rows.items():
        values = variance_results[item]
        ws.cell(row=row_num, column=1).value = item

        if item in SUBTOTALS:
            ws.cell(row=row_num, column=2).value = _subtotal_formula(item, "B", rows)
            ws.cell(row=row_num, column=3).value = _subtotal_formula(item, "C", rows)
        else:
            ws.cell(row=row_num, column=2).value = values["FY2024_Budget"]
            ws.cell(row=row_num, column=3).value = values["FY2025_Actual"]

        ws.cell(row=row_num, column=4).value = f"=C{row_num}-B{row_num}"
        ws.cell(row=row_num, column=5).value = f"=D{row_num}/ABS(B{row_num})"

        for col in (2, 3, 4):
            ws.cell(row=row_num, column=col).number_format = ACCT_FORMAT
        ws.cell(row=row_num, column=5).number_format = PCT_FORMAT

        if item in SUBTOTALS:
            for col in range(1, 6):
                ws.cell(row=row_num, column=col).font = Font(bold=True)

    note_cell = ws.cell(row=rows["Income from Discontinued Operations"], column=5)
    note_cell.comment = Comment(DISCONTINUED_NOTE, COMMENT_AUTHOR)

    _set_widths(ws, {"A": 40, "B": 18, "C": 16, "D": 12, "E": 13})
    return ws


def _build_forecast(wb, variance_results, assumptions=None):
    assumptions = get_assumptions(assumptions)
    ws = wb.create_sheet("Forecast")

    ws["A1"] = "Siemens AG - FY2026 Forecast"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = "(in € millions)"

    headers = ["Line Item", "FY2024 Actual", "FY2025 Actual", "FY2026 Forecast"]
    for col_num, header in enumerate(headers, start=1):
        cell = ws.cell(row=4, column=col_num, value=header)
        cell.font = Font(bold=True)

    rows = _layout(start_row=6)

    # Assumptions block sits below the statement: blank, title, blank, values.
    assumption_start = max(rows.values()) + 4
    assumption_rows = {name: assumption_start + i
                       for i, name in enumerate(ASSUMPTION_ORDER)}

    def a_ref(name):
        return f"B{assumption_rows[name]}"

    forecast_formulas = {
        "Revenue": f"=C{rows['Revenue']}*(1+{a_ref('Revenue Growth')})",
        "Cost of Sales": f"=C{rows['Cost of Sales']}*(1+{a_ref('Cost of Sales Growth')})",
        "Gross Profit": f"=D{rows['Revenue']}+D{rows['Cost of Sales']}",
        "Research & Development Expenses":
            f"=C{rows['Research & Development Expenses']}*(1+{a_ref('R&D Growth')})",
        "Selling & General Administrative Expenses":
            f"=C{rows['Selling & General Administrative Expenses']}"
            f"*(1+{a_ref('Selling & Admin Growth')})",
        "Other Operating Income": f"=C{rows['Other Operating Income']}",
        "Other Operating Expenses": f"=C{rows['Other Operating Expenses']}",
        "Income from Equity Method Investments":
            f"=C{rows['Income from Equity Method Investments']}",
        "Operating Income":
            "=" + "+".join(f"D{rows[item]}" for item in [
                "Gross Profit", "Research & Development Expenses",
                "Selling & General Administrative Expenses", "Other Operating Income",
                "Other Operating Expenses", "Income from Equity Method Investments"]),
        "Interest Income":
            f"=C{rows['Interest Income']}*(1+{a_ref('Interest Income Change')})",
        "Interest Expenses":
            f"=C{rows['Interest Expenses']}*(1+{a_ref('Interest Expenses Change')})",
        "Other Financial Income/(Expenses)": f"=C{rows['Other Financial Income/(Expenses)']}",
        "Income Before Tax":
            "=" + "+".join(f"D{rows[item]}" for item in [
                "Operating Income", "Interest Income", "Interest Expenses",
                "Other Financial Income/(Expenses)"]),
        "Income Tax Expenses":
            f"=-D{rows['Income Before Tax']}*{a_ref('Effective Tax Rate')}",
        "Net Income (Continuing Operations)":
            f"=D{rows['Income Before Tax']}+D{rows['Income Tax Expenses']}",
        "Income from Discontinued Operations": f"={a_ref('Discontinued Operations')}",
        "Net Income":
            f"=D{rows['Net Income (Continuing Operations)']}"
            f"+D{rows['Income from Discontinued Operations']}",
    }

    for item, row_num in rows.items():
        values = variance_results[item]
        ws.cell(row=row_num, column=1).value = item

        if item in SUBTOTALS:
            ws.cell(row=row_num, column=2).value = _subtotal_formula(item, "B", rows)
            ws.cell(row=row_num, column=3).value = _subtotal_formula(item, "C", rows)
        else:
            ws.cell(row=row_num, column=2).value = values["FY2024_Budget"]
            ws.cell(row=row_num, column=3).value = values["FY2025_Actual"]

        ws.cell(row=row_num, column=4).value = forecast_formulas[item]

        for col in (2, 3, 4):
            ws.cell(row=row_num, column=col).number_format = ACCT_FORMAT

        if item in SUBTOTALS:
            for col in range(1, 5):
                ws.cell(row=row_num, column=col).font = Font(bold=True)

    header_cell = ws.cell(row=assumption_start - 2, column=1, value="Key Assumptions")
    header_cell.font = Font(bold=True)

    for name, row_num in assumption_rows.items():
        ws.cell(row=row_num, column=1).value = name
        cell = ws.cell(row=row_num, column=2)
        cell.value = assumptions[name]
        if name != "Discontinued Operations":
            cell.number_format = PCT_FORMAT

    _set_widths(ws, {"A": 40, "B": 16, "C": 17, "D": 19})
    return ws


# A section header is a numbered title, either alone on its line or followed by
# the body after a dash or colon: "1. Headline" / "1. Headline - Net income...".
HEADER_WITH_BODY = re.compile(r"^(\d+\.\s+[^—–:]{1,60}?)\s*(?:[—–:]|\s-\s)\s*(.+)$")
HEADER_ALONE = re.compile(r"^\d+\.\s+\S.{0,60}$")


def _split_commentary(commentary):
    """Split the AI commentary into (header, body) pairs.

    The model wraps headers in markdown and sometimes runs the body onto the
    same line, so both forms are handled and the markdown is stripped.
    """
    sections = []
    current_header = None
    current_body = []

    def flush():
        if current_header is not None or current_body:
            sections.append((current_header, " ".join(current_body)))

    for raw_line in commentary.splitlines():
        line = raw_line.strip().lstrip("#").replace("**", "").strip()
        if not line:
            continue

        match = HEADER_WITH_BODY.match(line)
        if match:
            flush()
            current_header = match.group(1).strip()
            current_body = [match.group(2).strip()]
        elif HEADER_ALONE.match(line):
            flush()
            current_header = line
            current_body = []
        else:
            current_body.append(line)

    flush()
    return sections


def _build_commentary(wb, commentary):
    ws = wb.create_sheet("Variance Commentary")

    _set_widths(ws, {"A": 3, "B": 100})

    title = ws["B2"]
    title.value = "Siemens AG — FY2025 vs FY2024 Variance Commentary"
    title.font = Font(bold=True, size=14)
    title.alignment = Alignment(wrap_text=True, vertical="top")

    subtitle = ws["B4"]
    subtitle.value = PREPARED_BY
    subtitle.alignment = Alignment(wrap_text=True, vertical="top")

    row_num = 6
    for header, body in _split_commentary(commentary):
        if header:
            cell = ws.cell(row=row_num, column=2, value=header)
            cell.font = Font(bold=True)
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            row_num += 1
        if body:
            cell = ws.cell(row=row_num, column=2, value=body)
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            ws.row_dimensions[row_num].height = 60
            row_num += 1
        row_num += 1

    return ws


def build_report(file_bytes, variance_results, commentary, assumptions=None):
    """Enrich the uploaded 3-statement workbook with three analysis tabs.

    Takes the uploaded file's bytes and returns the finished workbook's bytes;
    nothing touches disk.

    data_only stays at its default of False so the existing Income Statement /
    Balance Sheet / Cash Flow formulas survive the round-trip instead of being
    flattened to static values. The round-trip does drop openpyxl's cached
    formula results, so fullCalcOnLoad is set to make Excel recalculate on open
    rather than showing blanks.
    """
    wb = openpyxl.load_workbook(io.BytesIO(file_bytes))

    for sheet_name in ["Budget vs Actual", "Forecast", "Variance Commentary"]:
        if sheet_name in wb.sheetnames:
            del wb[sheet_name]

    _build_budget_vs_actual(wb, variance_results)
    _build_forecast(wb, variance_results, assumptions)
    _build_commentary(wb, commentary)

    if wb.calculation is None:
        wb.calculation = CalcProperties()
    wb.calculation.fullCalcOnLoad = True

    out = io.BytesIO()
    wb.save(out)
    out.seek(0)
    return out.getvalue()


def generate_output_filename():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"fpa_model_{timestamp}.xlsx"
