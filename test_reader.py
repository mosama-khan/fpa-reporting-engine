from src.excel_reader import read_income_statement
from src.variance_calculator import calculate_subtotals, calculate_variance
from src.forecast_calculator import calculate_forecast
from src.narrative_generator import generate_commentary
from src.report_builder import (build_report, find_missing_line_items,
                                generate_output_filename)

INPUT_PATH = "data/siemens_fpa_raw.xlsx"

raw_data = read_income_statement(INPUT_PATH, "Income Statement")

missing = find_missing_line_items(raw_data)
if missing:
    raise SystemExit("Missing line items: " + ", ".join(missing))

full_data = calculate_subtotals(raw_data)
variance_results = calculate_variance(full_data)

forecast = calculate_forecast(full_data)
print(f"FY2026 Revenue forecast: {forecast['Revenue']:,.2f}")
print(f"FY2026 Net Income forecast: {forecast['Net Income']:,.2f}")

print("Generating commentary...")
commentary = generate_commentary(variance_results)

print("Building model...")
output_path = generate_output_filename()
final_path = build_report(INPUT_PATH, variance_results, commentary, output_path)

print(f"Model saved to: {final_path}")
