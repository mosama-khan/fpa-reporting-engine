import openpyxl
from openpyxl.styles import Font, Alignment
from datetime import datetime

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

def build_report(variance_results, commentary, output_path):
    wb = openpyxl.Workbook()
    ws1 = wb.active
    ws1.title = "Variance Analysis"

    ws1["A1"] = "Siemens AG - FY2025 vs FY2024 Variance Analysis"
    ws1["A1"].font = Font(bold=True, size=14)

    headers = ["Line Item", "FY2024 Budget", "FY2025 Actual", "Variance", "Variance %"]
    for col_num, header in enumerate(headers, start=1):
        cell = ws1.cell(row=3, column=col_num)
        cell.value = header
        cell.font = Font(bold=True)

    row_num = 4
    for item in REPORT_ORDER:
        if item is None:
            row_num += 1
            continue

        values = variance_results[item]
        ws1.cell(row=row_num, column=1).value = item
        ws1.cell(row=row_num, column=2).value = values["FY2024_Budget"]
        ws1.cell(row=row_num, column=3).value = values["FY2025_Actual"]
        ws1.cell(row=row_num, column=4).value = values["Variance"]

        acct_format = "#,##0;(#,##0)"
        ws1.cell(row=row_num, column=2).number_format = acct_format
        ws1.cell(row=row_num, column=3).number_format = acct_format
        ws1.cell(row=row_num, column=4).number_format = acct_format

        pct = values["Variance_Pct"]
        if pct is not None:
            ws1.cell(row=row_num, column=5).value = pct
            ws1.cell(row=row_num, column=5).number_format = "0.0%"
        else:
            ws1.cell(row=row_num, column=5).value = "N/M"

        if item in ["Gross Profit", "Operating Income", "Income Before Tax",
                    "Net Income (Continuing Operations)", "Net Income"]:
            for col in range(1, 6):
                ws1.cell(row=row_num, column=col).font = Font(bold=True)

        row_num += 1

    column_widths = {"A": 40, "B": 16, "C": 16, "D": 14, "E": 12}
    for col_letter, width in column_widths.items():
        ws1.column_dimensions[col_letter].width = width

    ws2 = wb.create_sheet("Commentary")
    ws2["B2"] = "Siemens AG - FY2025 vs FY2024 Variance Commentary"
    ws2["B2"].font = Font(bold=True, size=14)
    ws2.column_dimensions["A"].width = 3
    ws2.column_dimensions["B"].width = 100
    ws2["B4"] = commentary
    ws2["B4"].alignment = Alignment(wrap_text=True, vertical="top")
    ws2.row_dimensions[4].height = 400

    wb.save(output_path)
    return output_path

def generate_output_filename():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"outputs/variance_report_{timestamp}.xlsx"