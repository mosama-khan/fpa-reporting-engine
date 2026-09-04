"""FY2026 forecast logic.

The Excel sheet itself is formula-driven (see report_builder), but the same
arithmetic is reproduced here in Python so the wiring can be validated and the
figures reused elsewhere without opening the workbook.
"""

DEFAULT_ASSUMPTIONS = {
    "Revenue Growth": 0.07,
    "Cost of Sales Growth": 0.07,
    "R&D Growth": 0.04,
    "Selling & Admin Growth": 0.03,
    "Interest Income Change": -0.05,
    "Interest Expenses Change": 0.05,
    "Discontinued Operations": 0,
    "Effective Tax Rate": 0.26,
}

# Order of the assumptions block on the Forecast sheet (A29:B36).
ASSUMPTION_ORDER = [
    "Revenue Growth",
    "Cost of Sales Growth",
    "R&D Growth",
    "Selling & Admin Growth",
    "Interest Income Change",
    "Interest Expenses Change",
    "Discontinued Operations",
    "Effective Tax Rate",
]


def get_assumptions(overrides=None):
    assumptions = dict(DEFAULT_ASSUMPTIONS)
    if overrides:
        assumptions.update(overrides)
    return assumptions


def calculate_forecast(data, assumptions=None):
    """Return {line item: FY2026 value} from FY2025 actuals plus assumptions.

    `data` is the dict produced by calculate_subtotals(), i.e. each line item
    maps to {"FY2025": x, "FY2024": y}.
    """
    a = get_assumptions(assumptions)

    def fy2025(item):
        return data[item]["FY2025"]

    revenue = fy2025("Revenue") * (1 + a["Revenue Growth"])
    cost_of_sales = fy2025("Cost of Sales") * (1 + a["Cost of Sales Growth"])
    gross_profit = revenue + cost_of_sales

    rnd = fy2025("Research & Development Expenses") * (1 + a["R&D Growth"])
    sga = fy2025("Selling & General Administrative Expenses") * (1 + a["Selling & Admin Growth"])
    other_operating_income = fy2025("Other Operating Income")
    other_operating_expenses = fy2025("Other Operating Expenses")
    equity_method = fy2025("Income from Equity Method Investments")

    operating_income = (gross_profit + rnd + sga + other_operating_income
                        + other_operating_expenses + equity_method)

    interest_income = fy2025("Interest Income") * (1 + a["Interest Income Change"])
    interest_expenses = fy2025("Interest Expenses") * (1 + a["Interest Expenses Change"])
    other_financial = fy2025("Other Financial Income/(Expenses)")

    income_before_tax = (operating_income + interest_income + interest_expenses
                         + other_financial)

    income_tax = -income_before_tax * a["Effective Tax Rate"]
    net_income_continuing = income_before_tax + income_tax

    discontinued = a["Discontinued Operations"]
    net_income = net_income_continuing + discontinued

    return {
        "Revenue": revenue,
        "Cost of Sales": cost_of_sales,
        "Gross Profit": gross_profit,
        "Research & Development Expenses": rnd,
        "Selling & General Administrative Expenses": sga,
        "Other Operating Income": other_operating_income,
        "Other Operating Expenses": other_operating_expenses,
        "Income from Equity Method Investments": equity_method,
        "Operating Income": operating_income,
        "Interest Income": interest_income,
        "Interest Expenses": interest_expenses,
        "Other Financial Income/(Expenses)": other_financial,
        "Income Before Tax": income_before_tax,
        "Income Tax Expenses": income_tax,
        "Net Income (Continuing Operations)": net_income_continuing,
        "Income from Discontinued Operations": discontinued,
        "Net Income": net_income,
    }
