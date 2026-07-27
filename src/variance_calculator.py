def calculate_subtotals(data):
    for year in ["FY2025", "FY2024"]:
        gross_profit = data["Revenue"][year] + data["Cost of Sales"][year]

        operating_income = (gross_profit + data["Research & Development Expenses"][year]
                             + data["Selling & General Administrative Expenses"][year]
                             + data["Other Operating Income"][year]
                             + data["Other Operating Expenses"][year]
                             + data["Income from Equity Method Investments"][year])
        
        interest_net = (data["Interest Income"][year] + data["Interest Expenses"][year]
                         + data["Other Financial Income/(Expenses)"][year])
        
        income_before_tax = operating_income + interest_net

        net_income_continuing = income_before_tax + data["Income Tax Expenses"][year]

        net_income = net_income_continuing + data["Income from Discontinued Operations"][year]

        data["Gross Profit"] = data.get("Gross Profit", {})
        data["Gross Profit"][year] = gross_profit

        data["Operating Income"] = data.get("Operating Income", {})
        data["Operating Income"][year] = operating_income

        data["Income Before Tax"] = data.get("Income Before Tax", {})
        data["Income Before Tax"][year] = income_before_tax

        data["Net Income (Continuing Operations)"] = data.get("Net Income (Continuing Operations)", {})
        data["Net Income (Continuing Operations)"][year] = net_income_continuing

        data["Net Income"] = data.get("Net Income", {})
        data["Net Income"][year] = net_income

    return data

def calculate_variance(data):
    variance_results = {}
    for item in data:
        budget = data[item]["FY2024"]
        actual = data[item]["FY2025"]

        variance = actual - budget

        if budget != 0:
            variance_pct = variance / abs(budget)
        else:
            variance_pct = None

        variance_results[item] = {
            "FY2024_Budget": budget,
            "FY2025_Actual": actual,
            "Variance": variance,
            "Variance_Pct": variance_pct
        }

    return variance_results