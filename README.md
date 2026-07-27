> [!IMPORTANT]
> **Use `data/siemens_fpa_model.xlsx` for testing this project.** The engine currently matches line items by exact name and is verified accurate only against this file. For future expansion, line item names can be adjusted to match required file format. Infact, a separate logic can be added to the code that helps read multiple excel formats and title names. See Known limitations below before testing with other companies' financial statements.

# Automated FP&A Reporting Engine

A Python tool that reads a company's income statement from Excel, calculates variance analysis, and generates AI-written commentary — automating the manual FP&A variance reporting process into a single-click workflow with a web interface.

This project pairs with a manually-built Excel FP&A model (Siemens AG FY2025) as part of a broader finance + automation portfolio. The manual model was built first specifically to validate that the automated output here is analytically sound, not just plausible-sounding text.

## What it does

1. Reads an income statement from an uploaded `.xlsx` file by searching for line items by **name**, not fixed cell position
2. Calculates subtotals (Gross Profit, Operating Income, Income Before Tax, Net Income) from raw line items
3. Calculates variance and variance % for every line item, using the prior period as a budget proxy
4. Sends the variance data to an LLM (via Groq, running Llama 3.3 70B) to generate a structured, six-section variance commentary
5. Assembles everything into a formatted, downloadable Excel report with accounting-style number formatting

## Pipeline architecture

- **`src/excel_reader.py`** — searches a sheet for line items by name and extracts their values, so it works regardless of exactly which row a line item sits on
- **`src/variance_calculator.py`** — computes the five calculated subtotal rows and variance/variance % for all line items
- **`src/narrative_generator.py`** — builds a structured prompt from the variance data and calls the Groq API to generate commentary
- **`src/report_builder.py`** — writes a two-sheet Excel workbook (Variance Analysis + Commentary) with proper formatting, saved with a timestamp so runs never overwrite each other
- **`app.py`** — Streamlit web interface tying the whole pipeline together with file upload, a generate button, and a download button

## How to use it

**Setup (one-time):**

1. Clone this repository
2. Create a virtual environment: `python -m venv venv`
3. Activate it: `venv\Scripts\activate` (Windows) or `source venv/bin/activate` (Mac/Linux)
4. Install dependencies: `pip install -r requirements.txt`
5. Get a free API key at [console.groq.com](https://console.groq.com)
6. Create a file named `.env` in the project root containing: `GROQ_API_KEY=your_key_here`

**Running the app:**

1. With the virtual environment active, run: `streamlit run app.py`
2. A browser tab opens automatically
3. Upload an income statement Excel file
4. Confirm or edit the sheet name to read (default: "Income Statement")
5. Click **Generate Report**
6. Review the commentary on-screen, then click **Download Full Report** to save the formatted Excel file

## Testing this project

**A sample file, `data/siemens_fpa_model.xlsx`, is included in this repository and is the recommended way to test the pipeline.** It's built from Siemens AG's real FY2025 Consolidated Financial Statements and its Income Statement tab is structured with the exact line item names and layout `excel_reader.py` is currently built to search for. Testing with this file will reliably reproduce the results shown in this README.

## Known limitations

- **Line item name matching is currently hardcoded to a specific set of English-language line item names** (e.g. "Revenue," "Cost of Sales," "Income from Equity Method Investments"). A different company's income statement using different terminology, a different language, or a materially different structure (e.g. extra or missing line items) will likely not extract correctly without modifying the `line_items` list in `excel_reader.py`. **For now, accurate results are only guaranteed using the included sample file** — testing against other companies' financial statements will require updating this list to match their exact terminology first.
- **The AI commentary prompt contains Siemens-specific business context** (the FY2025 Innomotics divestment) hardcoded directly into the prompt in `narrative_generator.py`. This was necessary for the AI to correctly interpret the large one-time gain in "Income from Discontinued Operations" without hallucinating an explanation. For true general-purpose use, this context should be refactored into a configurable input (e.g. a free-text field in the Streamlit interface) rather than hardcoded text.
- **Scope is limited to the Income Statement.** The tool does not currently read or analyze the Balance Sheet, Cash Flow Statement, or produce a forecast — these exist in the accompanying manual Excel model but have not yet been automated here.
- **Uses Groq (Llama 3.3 70B) rather than a frontier commercial model like Claude or GPT-4-class models.** Groq was chosen for this project specifically because it offers genuinely free API access with no credit card, making the project fully reproducible by anyone without cost. In testing, this model required deliberate prompt engineering to avoid hallucinating unsupported figures (see commit history / development notes) and to produce analytically deep commentary rather than generic summary language. A production deployment of this tool would likely benefit from a stronger model (e.g. Claude or GPT-4-class), particularly for nuanced interpretation of complex or unusual financial statement items the current prompt hasn't been tested against.
- **AI-generated commentary should be reviewed, not trusted blindly.** During development, an earlier prompt version caused the model to fabricate a plausible-looking but unverified margin percentage that wasn't present in the source data. The current prompt explicitly instructs the model not to calculate figures beyond what's provided, but any LLM output in a financial context should be fact-checked before use in a real report.
- **Not designed for concurrent multi-user deployment.** The uploaded file is temporarily saved to a fixed filename (`data/temp_upload.xlsx`). If deployed publicly and used by multiple people simultaneously, near-simultaneous uploads could overwrite one another mid-processing. This is not an issue for local, single-user use, which is how this project has been built and tested.

## Tech stack

Python, pandas, openpyxl, Streamlit, Groq API (Llama 3.3 70B)

## Related work

The Excel file used for testing (`data/siemens_fpa_model.xlsx`) is the same hand-built FP&A model this project is designed to automate. It's a full 5-statement model — Income Statement, Balance Sheet, Cash Flow Statement, Budget vs Actual, and Forecast — built manually from Siemens AG's FY2025 Consolidated Financial Statements, including hand-written variance commentary with documented assumptions and sourcing.

That manual build came first, deliberately — so the AI-generated commentary produced by this engine could be judged against real analyst reasoning, rather than accepted at face value. This engine currently automates only the Income Statement and variance/commentary workflow; the other four tabs in the Excel model are not yet part of the automated pipeline (see Known Limitations above).