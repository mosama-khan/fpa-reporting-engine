import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

def generate_commentary(variance_results):
    summary_lines = []
    for item, values in variance_results.items():
        pct = values["Variance_Pct"]
        pct_text = f"{pct:.1%}" if pct is not None else "N/M"
        line = f"{item}: Budget {values['FY2024_Budget']}, Actual {values['FY2025_Actual']}, Variance {values['Variance']} ({pct_text})"
        summary_lines.append(line)

    financials_text = "\n".join(summary_lines)

    prompt = f"""You are a senior FP&A analyst writing variance commentary for the CFO of Siemens AG, comparing FY2025 actuals against FY2024 (used as a budget proxy, since Siemens does not publish internal budgets).

Important context you must incorporate:
- In October 2024, Siemens sold Innomotics (its electrical motor and large-drive business), generating a one-time gain of approximately €2,059m in FY2025, recorded under "Income from Discontinued Operations."
- This gain does not repeat in future years.

Your job is not just to report numbers, but to interrogate them. For each section below, follow this pattern: state the headline number, then ask whether it flatters or understates the true underlying performance, then explain the real driver.

Write commentary covering exactly these six sections, each 2-4 sentences:
1. Headline — state overall net income change, then immediately note whether operating income tells a different story.
2. Revenue — state the growth, then assess whether it is strong or modest relative to a company of Siemens' scale.
3. Margin — directly compare the Revenue variance % against the Cost of Sales variance % (both are provided in the data below) and state explicitly which grew faster and what that implies about pricing power or cost control.
4. Operating Income — explain why this metric matters more than net income for judging core business health.
5. Below the operating line — explain precisely how much of the net income change is due to the non-recurring Innomotics gain versus the continuing business, and state the continuing-operations trend explicitly.
6. Priority recommendation — state one specific, actionable priority for management, tied to what will happen in FY2026 when the one-time gain does not repeat.

Only use the exact figures provided below — do not calculate or state any percentage, ratio, or margin figure that is not directly computable from these numbers. If you compute a percentage, only use variance percentages already given.

Keep the total under 400 words. Write in a direct, analytical tone — no generic phrases like "strong performance" without justification.

Financial data:
{financials_text}
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0.3,
        # gpt-oss-120b is a reasoning model: this budget covers reasoning tokens
        # as well as the answer, so 600 truncated the commentary to nothing.
        max_tokens=3000
    )

    return response.choices[0].message.content