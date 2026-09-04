import copy
import hashlib
import io

import streamlit as st

from src.dashboard.layout import render_dashboard
from src.excel_reader import EXPECTED_LINE_ITEMS, read_income_statement
from src.forecast_calculator import DEFAULT_ASSUMPTIONS
from src.variance_calculator import calculate_subtotals, calculate_variance
from src.narrative_generator import generate_commentary
from src.report_builder import build_report, generate_output_filename

st.set_page_config(page_title="FPA Reporting Engine", layout="wide")


@st.cache_data(show_spinner=False)
def cached_commentary(variance_results):
    """Commentary is the only expensive step; cache it so reruns never re-call the API."""
    return generate_commentary(variance_results)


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
    file_bytes = uploaded_file.getvalue()
    file_hash = hashlib.md5(file_bytes).hexdigest()

    # A new file invalidates everything derived from the old one.
    if st.session_state.get("file_hash") != file_hash:
        for k in ("variance", "commentary", "wb_bytes", "base", "generated"):
            st.session_state.pop(k, None)
        st.session_state.file_hash = file_hash

    sheet_name = st.text_input("Sheet name", value="Income Statement")

    # Runs ONCE, only in the rerun where the button was clicked.
    if st.button("Generate Model", type="primary"):
        with st.spinner("Reading workbook..."):
            raw = read_income_statement(io.BytesIO(file_bytes), sheet_name)

        missing = [i for i in EXPECTED_LINE_ITEMS if i not in raw]
        if missing:
            st.error(f"Could not find {len(missing)} line items: {', '.join(missing)}")
            st.stop()

        # calculate_subtotals mutates and returns its input, so copy on the way in.
        full = calculate_subtotals(copy.deepcopy(raw))
        variance = calculate_variance(copy.deepcopy(full))

        with st.spinner("Generating commentary..."):
            try:
                commentary = cached_commentary(variance)
            except Exception as e:
                st.error(f"Commentary generation failed: {e}")
                st.stop()

        with st.spinner("Building workbook..."):
            wb_bytes = build_report(file_bytes, variance, commentary)

        st.session_state.update(variance=variance, commentary=commentary,
                                wb_bytes=wb_bytes, base=full,
                                file_bytes=file_bytes, generated=True)

# Runs on EVERY rerun -- deliberately NOT nested inside the button block, so the
# dashboard survives slider interaction.
if st.session_state.get("generated"):
    render_dashboard(st.session_state.variance, st.session_state.base,
                     DEFAULT_ASSUMPTIONS)

    st.divider()
    st.download_button("Download Model", st.session_state.wb_bytes,
                       file_name=generate_output_filename())
    if st.button("Start over"):
        st.session_state.clear()
        st.rerun()
