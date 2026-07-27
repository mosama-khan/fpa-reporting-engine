import pandas as pd

def read_income_statement(filepath, sheet_name):
    df = pd.read_excel(filepath, sheet_name=sheet_name, header=None)
    results = {}
    line_items = ["Revenue", "Cost of Sales", "Research & Development Expenses",
                  "Selling & General Administrative Expenses", "Other Operating Income",
                  "Other Operating Expenses", "Income from Equity Method Investments",
                  "Interest Income", "Interest Expenses", "Other Financial Income/(Expenses)",
                  "Income Tax Expenses", "Income from Discontinued Operations"]

    for item in line_items:
        match = df[df[0].astype(str).str.strip() == item]
        if not match.empty:
            row_index = match.index[0]
            fy2025 = df.iloc[row_index, 1]
            fy2024 = df.iloc[row_index, 2]
            results[item] = {"FY2025": fy2025, "FY2024": fy2024}

    return results