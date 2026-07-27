from src.excel_reader import read_income_statement
from src.variance_calculator import calculate_subtotals, calculate_variance
from src.narrative_generator import generate_commentary
from src.report_builder import build_report, generate_output_filename

raw_data = read_income_statement("data/siemens_fpa_model.xlsx", "Income Statement")
full_data = calculate_subtotals(raw_data)
variance_results = calculate_variance(full_data)

print("Generating commentary...")
commentary = generate_commentary(variance_results)

print("Building report...")
output_path = generate_output_filename()
final_path = build_report(variance_results, commentary, output_path)

print(f"Report saved to: {final_path}")