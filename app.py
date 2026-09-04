import streamlit as st

from src.excel_reader import read_income_statement
from src.variance_calculator import calculate_subtotals, calculate_variance
from src.narrative_generator import generate_commentary
from src.report_builder import (build_report, find_missing_line_items,
                                generate_output_filename)

st.set_page_config(page_title="FPA Reporting Engine", layout="wide")

st.title("Automated FP&A Reporting Engine")
st.write(
    "Upload a raw three-statement workbook — containing an Income Statement, a "
    "Balance Sheet and a Cash Flow sheet — and get the same workbook back with "
    "three added tabs: Budget vs Actual, Forecast and Variance Commentary. Your "
    "original sheets and their formulas are left untouched."
)

uploaded_file = st.file_uploader(
    "Upload raw workbook (Income Statement, Balance Sheet, Cash Flow)", type=["xlsx"]
)

if uploaded_file is not None:
    st.success("File uploaded successfully!")

    upload_path = "data/temp_upload.xlsx"
    with open(upload_path, "wb") as f:
        f.write(uploaded_file.getbuffer())

    sheet_name = st.text_input("Income Statement sheet name", value="Income Statement")

    if st.button("Build Model"):
        with st.spinner("Reading Excel file..."):
            raw_data = read_income_statement(upload_path, sheet_name)
            missing = find_missing_line_items(raw_data)

        if missing:
            st.error(
                "Could not find the following line items in the "
                f"'{sheet_name}' sheet:\n\n"
                + "\n".join(f"- {item}" for item in missing)
                + "\n\nCheck that column A uses these exact labels, then upload again."
            )
            st.stop()

        full_data = calculate_subtotals(raw_data)
        variance_results = calculate_variance(full_data)

        with st.spinner("Generating AI commentary..."):
            commentary = generate_commentary(variance_results)

        with st.spinner("Building model..."):
            output_path = generate_output_filename()
            final_path = build_report(upload_path, variance_results, commentary,
                                      output_path)

        st.success(f"Model generated: {final_path}")
        st.subheader("AI-Generated Commentary")
        st.write(commentary)

        with open(final_path, "rb") as file:
            st.download_button("Download Full Model", file,
                               file_name=final_path.split("/")[-1])
