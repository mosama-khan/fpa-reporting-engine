"""Plotly figure builders for the dashboard. No Streamlit imports here, so
these stay testable from a plain script.
"""

import copy

import plotly.graph_objects as go

from src.forecast_calculator import calculate_forecast, get_assumptions

# Diverging pair for polarity (favourable / unfavourable), plus a neutral for
# totals. Validated on a white surface: CVD dE 21.6, normal-vision 32.3, both
# poles clear 3:1 contrast.
FAVOURABLE = "#2a78d6"
UNFAVOURABLE = "#e34948"
NEUTRAL = "#c3c2b7"

# Categorical slots 1-3 for the three fiscal years (validated all-pairs).
SERIES = ["#2a78d6", "#eb6834", "#1baf7a"]

GRID = "#E2E8F0"
MUTED = "#898781"

# Text colours for the variance table, where the signed number carries the
# meaning and colour only reinforces it.
FAVOURABLE_TEXT = "#006300"
UNFAVOURABLE_TEXT = "#b3261e"

# Long statement labels are unreadable as axis ticks.
SHORT_LABELS = {
    "Research & Development Expenses": "R&D",
    "Selling & General Administrative Expenses": "SG&A",
    "Income from Equity Method Investments": "Equity Method",
    "Other Financial Income/(Expenses)": "Other Financial",
    "Net Income (Continuing Operations)": "Net Income (Cont.)",
    "Income from Discontinued Operations": "Discontinued Ops",
    "Other Operating Income": "Other Op. Income",
    "Other Operating Expenses": "Other Op. Expenses",
    "Income Tax Expenses": "Income Tax",
}

# The seven raw drivers that bridge FY2024 to FY2025 operating income. Using
# subtotals here would double-count.
OPERATING_DRIVERS = [
    "Revenue",
    "Cost of Sales",
    "Research & Development Expenses",
    "Selling & General Administrative Expenses",
    "Other Operating Income",
    "Other Operating Expenses",
    "Income from Equity Method Investments",
]

# Rate assumptions only. "Discontinued Operations" is an absolute euro amount,
# so flexing it by 2 percentage points is meaningless.
TORNADO_ASSUMPTIONS = [
    "Revenue Growth",
    "Cost of Sales Growth",
    "R&D Growth",
    "Selling & Admin Growth",
    "Interest Income Change",
    "Interest Expenses Change",
    "Effective Tax Rate",
]

TORNADO_LABELS = {
    "Revenue Growth": "Revenue",
    "Cost of Sales Growth": "Cost of Sales",
    "R&D Growth": "R&D",
    "Selling & Admin Growth": "SG&A",
    "Interest Income Change": "Interest Income",
    "Interest Expenses Change": "Interest Expenses",
    "Effective Tax Rate": "Tax Rate",
}


def short(item):
    return SHORT_LABELS.get(item, item)


def style(fig, height=None):
    """Shared chrome: transparent surfaces, recessive grid, tight margins."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=40, b=20),
        xaxis=dict(showgrid=False),
        yaxis=dict(gridcolor=GRID),
        font=dict(color="#0F172A"),
        legend=dict(orientation="h", yanchor="top", y=-0.12, x=0),
    )
    if height:
        fig.update_layout(height=height)
    return fig


def operating_income_waterfall(variance):
    """FY2024 operating income -> seven drivers -> FY2025 operating income."""
    start = variance["Operating Income"]["FY2024_Budget"]
    end = variance["Operating Income"]["FY2025_Actual"]
    drivers = [variance[item]["Variance"] for item in OPERATING_DRIVERS]

    bridged = start + sum(drivers)
    assert abs(bridged - end) < 1.0, (
        f"Waterfall does not tie: {start:,.0f} + drivers = {bridged:,.0f}, "
        f"but FY2025 operating income is {end:,.0f}"
    )

    labels = ["FY2024 Operating Income"] + [short(i) for i in OPERATING_DRIVERS] \
        + ["FY2025 Operating Income"]
    values = [start] + drivers + [end]
    measures = ["absolute"] + ["relative"] * 7 + ["total"]

    fig = go.Figure(go.Waterfall(
        orientation="v",
        measure=measures,
        x=labels,
        y=values,
        text=[f"{v:,.0f}" for v in values],
        textposition="outside",
        connector=dict(line=dict(color=GRID, width=1)),
        increasing=dict(marker=dict(color=FAVOURABLE)),
        decreasing=dict(marker=dict(color=UNFAVOURABLE)),
        totals=dict(marker=dict(color=NEUTRAL)),
        hovertemplate="%{x}<br>€%{y:,.0f}m<extra></extra>",
    ))
    fig.update_layout(title="Operating Income Bridge: FY2024 → FY2025 (€m)",
                      showlegend=False)
    fig.update_xaxes(tickangle=-30)
    return style(fig, height=460)


def variance_bar(variance, items):
    """Horizontal variance bars in euros. Never percent -- discontinued
    operations is +2322% and would flatten everything else to invisibility.
    """
    rows = sorted(items, key=lambda i: abs(variance[i]["Variance"]))
    values = [variance[i]["Variance"] for i in rows]
    colors = [FAVOURABLE if v >= 0 else UNFAVOURABLE for v in values]

    fig = go.Figure(go.Bar(
        orientation="h",
        x=values,
        y=[short(i) for i in rows],
        marker=dict(color=colors),
        hovertemplate="%{y}<br>€%{x:,.0f}m<extra></extra>",
    ))
    fig.update_layout(title="Variance vs FY2024 budget (€m)", showlegend=False)
    fig.update_layout(xaxis=dict(showgrid=True, gridcolor=GRID, zerolinecolor=MUTED),
                      yaxis=dict(showgrid=False))
    return style(fig, height=520)


def three_year_bars(base, forecast, metrics=None):
    """Grouped FY2024 / FY2025 / FY2026 comparison."""
    metrics = metrics or ["Revenue", "Operating Income", "Net Income"]
    labels = [short(m) for m in metrics]

    series = [
        ("FY2024", [base[m]["FY2024"] for m in metrics], SERIES[0]),
        ("FY2025", [base[m]["FY2025"] for m in metrics], SERIES[1]),
        ("FY2026", [forecast[m] for m in metrics], SERIES[2]),
    ]

    fig = go.Figure()
    for name, values, color in series:
        fig.add_trace(go.Bar(
            name=name,
            x=labels,
            y=values,
            marker=dict(color=color),
            text=[f"{v:,.0f}" for v in values],
            textposition="outside",
            cliponaxis=False,
            hovertemplate=name + "<br>%{x}<br>€%{y:,.0f}m<extra></extra>",
        ))
    fig.update_layout(title="FY2024 / FY2025 / FY2026 (€m)", barmode="group",
                      bargap=0.25, bargroupgap=0.05)
    style(fig, height=440)
    # after style(), which sets the shared margin -- the legend sits below the
    # axis labels and needs the extra bottom room
    fig.update_layout(margin=dict(l=20, r=20, t=40, b=70))
    return fig


def compute_tornado(base, assumptions, flex=0.02, metric="Net Income"):
    """Flex each rate assumption +/- `flex` independently, others held at their
    current values, and rank by absolute impact on the FY2026 metric.
    """
    assumptions = get_assumptions(assumptions)
    baseline = calculate_forecast(copy.deepcopy(base), assumptions)[metric]

    rows = []
    for name in TORNADO_ASSUMPTIONS:
        low_assumptions = dict(assumptions)
        low_assumptions[name] = assumptions[name] - flex
        high_assumptions = dict(assumptions)
        high_assumptions[name] = assumptions[name] + flex

        low = calculate_forecast(copy.deepcopy(base), low_assumptions)[metric]
        high = calculate_forecast(copy.deepcopy(base), high_assumptions)[metric]

        rows.append({
            "name": name,
            "label": TORNADO_LABELS[name],
            "low_delta": low - baseline,
            "high_delta": high - baseline,
            "impact": abs(high - low) / 2,
        })

    rows.sort(key=lambda r: r["impact"])
    return baseline, rows


def tornado_chart(rows, flex=0.02):
    """One span per assumption, from its low case to its high case.

    A single bar spanning low->high, rather than two coloured arms: which arm
    is favourable differs per assumption (-2pp on Cost of Sales *helps* net
    income), so colouring by input direction would mislead. Position relative
    to the zero line carries the meaning instead.
    """
    labels = [r["label"] for r in rows]
    lows = [min(r["low_delta"], r["high_delta"]) for r in rows]
    spans = [abs(r["high_delta"] - r["low_delta"]) for r in rows]

    fig = go.Figure(go.Bar(
        orientation="h",
        y=labels,
        x=spans,
        base=lows,
        marker=dict(color=FAVOURABLE),
        text=[f"±{r['impact']:,.0f}" for r in rows],
        textposition="outside",
        cliponaxis=False,
        customdata=[[r["low_delta"], r["high_delta"]] for r in rows],
        hovertemplate=("%{y}<br>−" + f"{flex:.0%}" + ": €%{customdata[0]:,.0f}m"
                       "<br>+" + f"{flex:.0%}" + ": €%{customdata[1]:,.0f}m"
                       "<extra></extra>"),
    ))
    fig.update_layout(
        title=f"Sensitivity of FY2026 Net Income to ±{flex:.0%} (€m)",
        showlegend=False,
    )
    fig.update_layout(xaxis=dict(showgrid=True, gridcolor=GRID, zerolinecolor=MUTED),
                      yaxis=dict(showgrid=False))
    return style(fig, height=420)
