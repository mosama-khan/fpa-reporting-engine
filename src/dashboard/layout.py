"""Streamlit rendering for the dashboard. Chart construction lives in charts.py."""

import copy

import pandas as pd
import streamlit as st

from src.dashboard import charts
from src.excel_reader import EXPECTED_LINE_ITEMS
from src.forecast_calculator import calculate_forecast
from src.report_builder import build_report, generate_output_filename

HEADLINE_METRICS = [
    # (line item, higher_is_better)
    ("Revenue", True),
    ("Operating Income", True),
    ("Net Income (Continuing Operations)", True),
    ("Net Income", True),
]

# (assumption name, slider key, min, max, step) -- defaults come from
# forecast_calculator.DEFAULT_ASSUMPTIONS so there is one source of truth.
SLIDERS = [
    ("Revenue Growth", "sl_revenue_growth", -0.10, 0.25, 0.005),
    ("Cost of Sales Growth", "sl_cost_growth", -0.10, 0.25, 0.005),
    ("R&D Growth", "sl_rnd_growth", -0.10, 0.25, 0.005),
    ("Selling & Admin Growth", "sl_sga_growth", -0.10, 0.25, 0.005),
    ("Interest Income Change", "sl_interest_income", -0.30, 0.30, 0.005),
    ("Interest Expenses Change", "sl_interest_expense", -0.30, 0.30, 0.005),
    ("Discontinued Operations", "sl_discontinued", 0.0, 3000.0, 50.0),
    ("Effective Tax Rate", "sl_tax_rate", 0.0, 0.50, 0.005),
]


def _metric_card(column, label, value, delta, higher_is_better=True):
    column.metric(
        charts.short(label),
        f"€{value:,.0f}m",
        f"{delta:,.0f}",
        delta_color="normal" if higher_is_better else "inverse",
    )


def _render_sidebar(defaults):
    """Eight assumption sliders. Keys make the values persist across reruns."""
    st.sidebar.header("FY2026 Assumptions")
    assumptions = {}
    for name, key, low, high, step in SLIDERS:
        if name == "Discontinued Operations":
            assumptions[name] = st.sidebar.slider(
                f"{name} (€m)", low, high, float(defaults[name]), step, key=key)
        else:
            assumptions[name] = st.sidebar.slider(
                name, low, high, float(defaults[name]), step, key=key,
                format="%.3f")
    if st.sidebar.button("Reset to defaults"):
        for _, key, _, _, _ in SLIDERS:
            st.session_state.pop(key, None)
        st.rerun()
    return assumptions


def _render_overview(variance, base):
    columns = st.columns(4)
    for column, (item, higher_is_better) in zip(columns, HEADLINE_METRICS):
        values = variance[item]
        _metric_card(column, item, values["FY2025_Actual"], values["Variance"],
                     higher_is_better)

    matched = [i for i in EXPECTED_LINE_ITEMS if i in base]
    missing = [i for i in EXPECTED_LINE_ITEMS if i not in base]
    if missing:
        st.warning(f"⚠️ {len(matched)}/{len(EXPECTED_LINE_ITEMS)} line items matched. "
                   f"Missing: {', '.join(missing)}")
    else:
        st.success(f"✅ {len(matched)}/{len(EXPECTED_LINE_ITEMS)} line items matched")

    with st.container(border=True):
        st.plotly_chart(charts.operating_income_waterfall(variance),
                        width="stretch")
        st.caption(
            "Bridges FY2024 operating income to FY2025 using the seven raw "
            "drivers. Subtotals are excluded — including them would double-count."
        )


def _variance_table(variance, items):
    frame = pd.DataFrame([
        {
            "Line Item": item,
            "Budget (FY2024)": variance[item]["FY2024_Budget"],
            "Actual (FY2025)": variance[item]["FY2025_Actual"],
            "Variance": variance[item]["Variance"],
            "Variance %": variance[item]["Variance_Pct"],
        }
        for item in items
    ])
    frame = frame.reindex(
        frame["Variance"].abs().sort_values(ascending=False).index
    ).reset_index(drop=True)

    def colour(value):
        if pd.isna(value):
            return ""
        colour_hex = (charts.FAVOURABLE_TEXT if value >= 0
                      else charts.UNFAVOURABLE_TEXT)
        return f"color: {colour_hex}; font-weight: 600"

    return (frame.style
            .map(colour, subset=["Variance"])
            .format({"Budget (FY2024)": "{:,.0f}", "Actual (FY2025)": "{:,.0f}",
                     "Variance": "{:+,.0f}", "Variance %": "{:+.1%}"}))


def _render_variance_detail(variance):
    items = [i for i in variance if i in EXPECTED_LINE_ITEMS
             or i in ("Gross Profit", "Operating Income", "Income Before Tax",
                      "Net Income (Continuing Operations)", "Net Income")]

    st.subheader("Variance detail")
    st.caption("Sorted by absolute variance, largest first — not statement order.")
    with st.container(border=True):
        st.dataframe(_variance_table(variance, items), width="stretch",
                     hide_index=True)

    with st.container(border=True):
        st.plotly_chart(charts.variance_bar(variance, items), width="stretch")
        st.caption(
            "Euros, not percent: Income from Discontinued Operations moved "
            "+2,322%, which would flatten every other bar to invisibility."
        )

    st.subheader("AI commentary")
    with st.container(border=True):
        st.markdown(st.session_state.commentary)


def _render_scenario(base, variance, assumptions):
    forecast = calculate_forecast(copy.deepcopy(base), assumptions)

    columns = st.columns(3)
    for column, item in zip(columns, ["Revenue", "Operating Income", "Net Income"]):
        change = forecast[item] - base[item]["FY2025"]
        column.metric(f"FY2026 {charts.short(item)}", f"€{forecast[item]:,.0f}m",
                      f"{change:,.0f} vs FY2025")

    with st.container(border=True):
        st.plotly_chart(charts.three_year_bars(base, forecast), width="stretch")

    with st.container(border=True):
        _, rows = charts.compute_tornado(base, assumptions)
        st.plotly_chart(charts.tornado_chart(rows), width="stretch")
        st.caption(
            "Each assumption flexed ±2pp independently, others held at their "
            "current slider values. Discontinued Operations is excluded — it is "
            "an absolute euro amount, so a percentage-point flex is meaningless."
        )

    st.subheader("Export")
    st.caption("Rebuilds the workbook with the current slider values written into "
               "the Forecast sheet's assumptions block. No API call is made — the "
               "commentary is reused from this session.")

    if st.button("Prepare workbook with current assumptions"):
        with st.spinner("Building workbook..."):
            st.session_state.scenario_wb = build_report(
                st.session_state.file_bytes,
                variance,
                st.session_state.commentary,
                assumptions,
            )

    if st.session_state.get("scenario_wb"):
        st.download_button("Download workbook with current assumptions",
                           st.session_state.scenario_wb,
                           file_name=generate_output_filename())


def render_dashboard(variance, base, defaults):
    assumptions = _render_sidebar(defaults)

    overview, detail, scenario = st.tabs(
        ["Overview", "Variance Detail", "Scenario"])

    with overview:
        _render_overview(variance, base)
    with detail:
        _render_variance_detail(variance)
    with scenario:
        _render_scenario(base, variance, assumptions)
