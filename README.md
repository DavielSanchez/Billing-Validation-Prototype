# Billing Validation Prototype

Automated billing discrepancy detection for enterprise services firms. Cross-references employee timesheets, contract rates, and billing reports to flag errors before invoices reach the client.

## What It Does

- Detects **rate mismatches** (billed rate ≠ contract rate)
- Detects **overbilling** (billed hours > hours worked)
- Detects **contract violations** (billed hours > max allowed per week)
- Flags **missing timesheet records** (billing exists but no timesheet entry)
- Flags **missing contracts** (billing exists for a project with no contract)
- Calculates **financial impact** per record — overcharge or undercharge in USD
- Generates AI-powered corrective guidance per flagged record

## Project Structure

```
├── app/
│   └── app.py              # Streamlit web interface
├── data/
│   ├── billing.csv         # Billed hours and rates
│   ├── contracts.csv       # Contract rates and hour limits per project
│   └── timesheet.csv       # Actual hours worked per employee/project
├── output/
│   └── validation_report.csv  # Generated validation results
├── prompts/
│   └── system_prompt.txt   # AI system prompt (kept separate from code)
├── src/
│   ├── ai_explainer.py     # Gemini AI integration for error explanation
│   └── validator.py        # Core validation logic
├── main.py                 # CLI entry point
├── requirements.txt
└── .env.example
```

## Setup

**1. Clone the repository**

```bash
git clone https://github.com/DavielSanchez/Billing-Validation-Prototype.git
cd billing-validation-prototype
```

**2. Create and activate virtual environment**

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python -m venv venv
source venv/bin/activate
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Configure environment**

```bash
cp .env.example .env
# Edit .env and paste your GEMINI_API_KEY
# A working API key is provided in the `.env` file included in the delivery email.
```

Get a free API key at [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)

## Running

### Web Interface (recommended)

```bash
streamlit run app/app.py
```

Upload the three CSV files (timesheet, contracts, billing) and click **Run Analysis**. Results can be exported as CSV or PDF, with optional AI explanations per flagged record.

### CLI

```bash
python main.py
```

Reads from `data/` and writes results to `output/validation_report.csv`.

## Input Data Format

**timesheet.csv**

| Employee_ID | Employee_Name | Project | Hours_Worked |
|-------------|--------------|---------|-------------|
| 101 | Alice | A | 40 |

**contracts.csv**

| Project | Rate_per_Hour | Max_Hours_Per_Week |
|---------|--------------|-------------------|
| A | 20 | 40 |

**billing.csv**

| Employee_ID | Project | Hours_Billed | Rate_Charged |
|-------------|---------|-------------|--------------|
| 101 | A | 40 | 20 |

## Validation Rules

| Flag | Condition |
|------|-----------|
| `RATE_MISMATCH` | `Rate_Charged != Rate_per_Hour` |
| `OVERBILLING` | `Hours_Billed > Hours_Worked` |
| `CONTRACT_VIOLATION` | `Hours_Billed > Max_Hours_Per_Week` |
| `MISSING_TIMESHEET` | Billing record has no matching timesheet entry |
| `MISSING_CONTRACT` | Billing record references a project not in contracts |

Multiple flags can apply to the same record simultaneously.

**Financial Impact** is calculated as `(Rate_Charged - Contract_Rate) × Hours_Billed`:

- Positive → client is being overcharged
- Negative → client is being undercharged (also a data integrity concern)
- Zero with other flags → the error is in hours, not rate

## Assumptions

- **Weekly granularity**: `Max_Hours_Per_Week` is compared directly against `Hours_Billed`. The input data is assumed to represent a single billing week. Multi-week datasets are not currently supported.
- **Rate mismatches in both directions are flagged**: Underbilling (`Rate_Charged < Rate_per_Hour`) is treated as an error because it may indicate a data entry mistake that should be reviewed before invoicing.
- **Employee names are optional in billing**: If a billing record has no matching timesheet entry, the employee is identified by their ID only.

## Extending for Multiple Clients

Contract rules are entirely data-driven via `contracts.csv`. To support a new client or project:

1. Add the project's row to `contracts.csv` with its own `Rate_per_Hour` and `Max_Hours_Per_Week`
2. No code changes required

Custom validation rules beyond the five built-in checks can be added to the `VALIDATION_RULES` list in `src/validator.py` — each rule is a dict with a `condition` lambda and a `message` lambda.

## AI Integration

Uses **Google Gemini 2.5 Flash** (with automatic fallback to older Gemini models) to generate plain-English corrective guidance for each flagged record. The AI prompt is defined in `prompts/system_prompt.txt`, kept separate from code so it can be tuned without touching the application logic.

> **Note on AI provider**: The test specification mentioned OpenAI/Claude as options. Gemini was chosen due to its generous free tier, which allows this prototype to run without a paid API subscription. The integration is isolated in `src/ai_explainer.py` and can be swapped for any other provider by replacing the `call_gemini` function.
