> [!IMPORTANT]
> **Use `data/siemens_fpa_raw.xlsx` to test this project.** It's the raw three-statement input the engine consumes — a workbook containing exactly `Income Statement`, `Balance Sheet` and `Cash Flow`, with live Excel formulas intact.
>
> Do **not** upload `data/siemens_fpa_model.xlsx` — that's the finished hand-built reference model (it already contains the output tabs), kept for comparison only. The engine matches line items by exact name and is verified only against the raw file — see Known limitations before trying other companies' statements.

## Related work

`data/siemens_fpa_model.xlsx` is the hand-built FP&A model this project automates — the five statements plus hand-written commentary, documented assumptions and sourcing, built manually from Siemens AG's FY2025 Consolidated Financial Statements as part of a broader finance + automation portfolio. It came first deliberately, so the AI commentary could be judged against real analyst reasoning rather than accepted at face value. The generated `Budget vs Actual` and `Forecast` tabs reproduce it cell-for-cell, formulas included.

# Automated FP&A Reporting Engine

Takes a raw three-statement Excel workbook, returns **the same workbook** with three analysis tabs appended, and serves an interactive dashboard for live scenario modelling.

## What it does

1. Reads the Income Statement by **line-item name**, not cell position, and refuses to continue unless all 12 raw items are found
2. Derives the five subtotals, then variance and variance % using FY2024 as a budget proxy
3. Projects FY2026 from FY2025 actuals using a documented assumptions block
4. Generates six-section variance commentary via Groq (`openai/gpt-oss-120b`)
5. Appends three tabs to the uploaded workbook, leaving the original three sheets untouched

| Added tab | Contents |
|---|---|
| **Budget vs Actual** | FY2024 vs FY2025, with variance and variance % as **live Excel formulas** |
| **Forecast** | FY2026 driven by a `Key Assumptions` block (`B29:B36`) — edit an assumption in Excel and the column recalculates |
| **Variance Commentary** | The AI commentary, bold section headers with body text beneath |

Every derived cell is a real formula, not a pasted value — the delivered workbook stays a working model.

## The dashboard

After one generation run it stays live indefinitely; moving a slider never re-calls the API or rebuilds the workbook.

- **Overview** — metric cards, line-item reconciliation, and a waterfall bridging FY2024 → FY2025 operating income through its seven raw drivers
- **Variance Detail** — line items ranked by absolute variance (not statement order), a variance bar chart in euros, and the commentary
- **Scenario** — eight assumption sliders driving live FY2026 recalculation, a three-year comparison, and a tornado chart ranking each assumption's impact on FY2026 net income. A separate button exports a workbook carrying the current slider values

## Architecture

| File | Role |
|---|---|
| `src/excel_reader.py` | Finds line items by name wherever they sit; exports `EXPECTED_LINE_ITEMS` |
| `src/variance_calculator.py` | The five subtotals, variance and variance % |
| `src/forecast_calculator.py` | FY2026 projection from an overridable assumptions dict; drives the Forecast sheet's formulas |
| `src/narrative_generator.py` | Prompt construction and the Groq call |
| `src/report_builder.py` | Loads with `data_only=False` so existing formulas survive, appends the tabs, returns bytes — no disk writes |
| `src/dashboard/charts.py` | Plotly builders (waterfall, variance bars, three-year, tornado); no Streamlit imports, so they stay testable |
| `src/dashboard/layout.py` | Dashboard tabs, metric cards, sliders |
| `app.py` | Upload → generate once → interact indefinitely |

## Setup

Built and tested on **Python 3.14**.

```bash
python -m venv venv
venv\Scripts\activate          # Windows; source venv/bin/activate on Mac/Linux
pip install -r requirements.txt
```

Get a free key at [console.groq.com](https://console.groq.com), then create a `.env` file in the project root:

```
GROQ_API_KEY=your_key_here
```

## Running it

Run `streamlit run app.py`, upload `data/siemens_fpa_raw.xlsx`, confirm the sheet name (default "Income Statement") and click **Generate Model** — the only step that calls the API. Then explore the tabs and move sliders freely. **Download Model** saves the workbook; the Scenario tab's **Prepare workbook with current assumptions** saves one carrying your slider values; **Start over** clears the session for a new upload.

## Verifying a run

At the default assumptions, FY2026 Revenue = **84,437.98** and FY2026 Net Income = **8,901.84**. The operating income bridge ties exactly: `10,420 + (2,984 − 2,408 − 283 − 843 + 437 + 114 − 430) = 9,991`.

`test_reader.py` runs the pipeline headlessly, prints both figures and writes the workbook to `outputs/` (git-ignored). The app itself writes nothing to disk.

## Known limitations

- **Line-item names are hardcoded** to a specific English set in `EXPECTED_LINE_ITEMS`. Different terminology, language or structure won't extract without editing that list. The app names any items it can't find and refuses to build a partial model, but accurate results are only guaranteed with the included sample file.
- **The prompt carries Siemens-specific context** (the FY2025 Innomotics divestment), hardcoded in `narrative_generator.py` so the model explains the one-time gain in "Income from Discontinued Operations" rather than inventing a reason. General-purpose use needs this as a configurable input.
- **Only the Income Statement is analysed.** Balance Sheet and Cash Flow pass through with formulas preserved, but no ratios or cash-flow analysis are derived from them yet.
- **Saving drops Excel's cached formula results**, inherent to an openpyxl load→save. `fullCalcOnLoad` makes Excel recalculate on open, but anything reading the file *without* calculating (pandas included) sees empty formula cells until Excel has opened and re-saved it. The dashboard is unaffected — its charts read Python-computed values, never the file.
- **Groq (`openai/gpt-oss-120b`) rather than a frontier model**, chosen for free API access so the project is reproducible at no cost. Being a reasoning model, its token budget covers reasoning *and* the answer — `max_tokens` must be generous or the commentary is silently truncated to nothing.
- **Review the commentary, don't trust it blindly.** An earlier prompt version fabricated a plausible margin percentage absent from the source data. The current prompt forbids figures beyond those provided, but LLM output in a financial context should always be fact-checked.
- **The forecast assumptions are judgement calls** based on Siemens management guidance, not model-derived outputs — which is why they're exposed as sliders and as an editable block in the sheet.

## Tech stack

Python, pandas, openpyxl, Streamlit, Plotly, Groq API (`openai/gpt-oss-120b`)

## License

MIT — see [LICENSE](LICENSE).
