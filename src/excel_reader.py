import pandas as pd

# The 12 raw line items read from the Income Statement. Subtotals are derived by
# variance_calculator, not read from the sheet. Exported so callers can check
# that a workbook yielded a complete set.
EXPECTED_LINE_ITEMS = ["Revenue", "Cost of Sales", "Research & Development Expenses",
                       "Selling & General Administrative Expenses", "Other Operating Income",
                       "Other Operating Expenses", "Income from Equity Method Investments",
                       "Interest Income", "Interest Expenses", "Other Financial Income/(Expenses)",
                       "Income Tax Expenses", "Income from Discontinued Operations"]


def read_income_statement(source, sheet_name):
    """Read the Income Statement into {item: {"FY2025": x, "FY2024": y}}.

    `source` may be a path or a file-like object (e.g. io.BytesIO), since
    pandas.read_excel accepts both.
    """
    df = pd.read_excel(source, sheet_name=sheet_name, header=None)
    results = {}
    line_items = EXPECTED_LINE_ITEMS

    for item in line_items:
        match = df[df[0].astype(str).str.strip() == item]
        if not match.empty:
            row_index = match.index[0]
            fy2025 = df.iloc[row_index, 1]
            fy2024 = df.iloc[row_index, 2]
            results[item] = {"FY2025": fy2025, "FY2024": fy2024}

    return results
