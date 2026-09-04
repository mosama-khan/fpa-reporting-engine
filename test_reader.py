import copy
import os

from src.excel_reader import EXPECTED_LINE_ITEMS, read_income_statement
from src.variance_calculator import calculate_subtotals, calculate_variance
from src.forecast_calculator import calculate_forecast
from src.narrative_generator import generate_commentary
from src.report_builder import build_report, generate_output_filename

INPUT_PATH = "data/siemens_fpa_raw.xlsx"

with open(INPUT_PATH, "rb") as f:
    file_bytes = f.read()

raw = read_income_statement(INPUT_PATH, "Income Statement")

missing = [i for i in EXPECTED_LINE_ITEMS if i not in raw]
if missing:
    raise SystemExit("Missing line items: " + ", ".join(missing))

full = calculate_subtotals(copy.deepcopy(raw))
variance = calculate_variance(copy.deepcopy(full))

forecast = calculate_forecast(full)
print(f"FY2026 Revenue forecast: {forecast['Revenue']:,.2f}")
print(f"FY2026 Net Income forecast: {forecast['Net Income']:,.2f}")

print("Generating commentary...")
commentary = generate_commentary(variance)

print("Building model...")
wb_bytes = build_report(file_bytes, variance, commentary)

os.makedirs("outputs", exist_ok=True)
output_path = os.path.join("outputs", generate_output_filename())
with open(output_path, "wb") as f:
    f.write(wb_bytes)

print(f"Model saved to: {output_path}")
