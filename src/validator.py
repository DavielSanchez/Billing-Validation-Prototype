import os
import pandas as pd

REQUIRED_BILLING_COLS   = {"Employee_ID", "Project", "Hours_Billed", "Rate_Charged"}
REQUIRED_TIMESHEET_COLS = {"Employee_ID", "Project", "Hours_Worked"}
REQUIRED_CONTRACT_COLS  = {"Project", "Rate_per_Hour", "Max_Hours_Per_Week"}

VALIDATION_RULES = [
    {
        "condition": lambda r: r["Rate_Charged"] != r["Rate_per_Hour"],
        "message":   lambda r: f"RATE_MISMATCH (billed ${r['Rate_Charged']}/h, contract ${r['Rate_per_Hour']}/h)",
    },
    {
        "condition": lambda r: r["Hours_Billed"] > r["Hours_Worked"],
        "message":   lambda r: f"OVERBILLING (billed {r['Hours_Billed']}h, worked {r['Hours_Worked']}h)",
    },
    {
        "condition": lambda r: r["Hours_Billed"] > r["Max_Hours_Per_Week"],
        "message":   lambda r: f"CONTRACT_VIOLATION (billed {r['Hours_Billed']}h, max allowed {r['Max_Hours_Per_Week']}h)",
    },
]

OUTPUT_COLS = [
    "Employee_ID", "Employee_Name", "Project",
    "Hours_Worked", "Max_Hours_Per_Week", "Contract_Rate",
    "Hours_Billed", "Rate_Charged", "Financial_Impact", "Flags", "Status"
]


def validate_columns(df, required, name):
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"{name} is missing required columns: {missing}")


def detect_flags(row):
    flags = [rule["message"](row) for rule in VALIDATION_RULES if rule["condition"](row)]
    return "; ".join(flags) if flags else "OK"


def build_missing_row(billing_row, flags_combined):
    return {
        "Employee_ID":        billing_row["Employee_ID"],
        "Employee_Name":      f"ID {billing_row['Employee_ID']}",
        "Project":            billing_row["Project"],
        "Hours_Worked":       None,
        "Max_Hours_Per_Week": None,
        "Contract_Rate":      None,
        "Financial_Impact":   None,
        "Hours_Billed":       billing_row["Hours_Billed"],
        "Rate_Charged":       billing_row["Rate_Charged"],
        "Flags":              flags_combined,
        "Status":             "ERROR",
    }


def find_missing_records(billing, timesheet, contracts):
    timesheet_keys    = set(zip(timesheet["Employee_ID"], timesheet["Project"]))
    contract_projects = set(contracts["Project"])

    missing_rows = []

    for _, row in billing.iterrows():
        key = (row["Employee_ID"], row["Project"])
        flags = []

        if key not in timesheet_keys:
            flags.append("MISSING_TIMESHEET (no hours worked record found for this employee/project)")
        if row["Project"] not in contract_projects:
            flags.append("MISSING_CONTRACT (no contract rules found for this project)")

        if flags:
            missing_rows.append(build_missing_row(row, "; ".join(flags)))

    return pd.DataFrame(missing_rows) if missing_rows else None


def validate_billing(timesheet, contracts, billing):
    validate_columns(billing,   REQUIRED_BILLING_COLS,   "billing.csv")
    validate_columns(timesheet, REQUIRED_TIMESHEET_COLS, "timesheet.csv")
    validate_columns(contracts, REQUIRED_CONTRACT_COLS,  "contracts.csv")

    missing_df = find_missing_records(billing, timesheet, contracts)

    merged = billing.merge(timesheet, on=["Employee_ID", "Project"])
    merged = merged.merge(contracts, on="Project")

    merged["Financial_Impact"] = (
        (merged["Rate_Charged"] - merged["Rate_per_Hour"]) * merged["Hours_Billed"]
    ).round(2)

    merged["Flags"]  = merged.apply(detect_flags, axis=1)
    merged["Status"] = merged["Flags"].apply(lambda f: "OK" if f == "OK" else "ERROR")
    merged = merged.rename(columns={"Rate_per_Hour": "Contract_Rate"})

    result = merged[OUTPUT_COLS].copy()

    if missing_df is not None:
        result = pd.concat([result, missing_df[OUTPUT_COLS]], ignore_index=True)

    return result


def save_report(result, output_path="output/validation_report.csv"):
    os.makedirs("output", exist_ok=True)
    result.to_csv(output_path, index=False)
    print(f"Report saved to {output_path}")