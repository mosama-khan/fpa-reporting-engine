import streamlit as st
from src.excel_reader import read_income_statement
from src.variance_calculator import calculate_subtotals, calculate_variance
from src.narrative_generator import generate_commentary
from src.report_builder import build_report, generate_output_filename

st.set_page_config(page_title="FPA Reporting Engine", layout="wide")

st.title("Automated FP&A Reporting Engine")
st.write("Upload a company's income statement to generate a variance analysis and AI-written commentary.")

uploaded_file = st.file_uploader("Upload Income Statement (Excel)", type=["xlsx"])

if uploaded_file is not None:
    st.success("File uploaded successfully!")

    with open("data/temp_upload.xlsx", "wb") as f:
        f.write(uploaded_file.getbuffer())

    sheet_name = st.text_input("Sheet name to read", value="Income Statement")

    if st.button("Generate Report"):
        with st.spinner("Reading Excel file..."):
            raw_data = read_income_statement("data/temp_upload.xlsx", sheet_name)
            full_data = calculate_subtotals(raw_data)
            variance_results = calculate_variance(full_data)

        with st.spinner("Generating AI commentary..."):
            commentary = generate_commentary(variance_results)

        with st.spinner("Building report..."):
            output_path = generate_output_filename()
            final_path = build_report(variance_results, commentary, output_path)

        st.success(f"Report generated: {final_path}")
        st.subheader("AI-Generated Commentary")
        st.write(commentary)

        with open(final_path, "rb") as file:
            st.download_button("Download Full Report", file, file_name=final_path.split("/")[-1])