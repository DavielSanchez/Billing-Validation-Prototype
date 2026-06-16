import pandas as pd

def validate_billing(timesheet, contracts, billing):

    timesheet_keys    = set(zip(timesheet["Employee_ID"], timesheet["Project"]))
    billing_keys      = set(zip(billing["Employee_ID"], billing["Project"]))
    contract_projects = set(contracts["Project"])

    missing_rows = []

    for emp_id, project in billing_keys - timesheet_keys:
        row = billing[(billing["Employee_ID"] == emp_id) & (billing["Project"] == project)].iloc[0]

        flags = []
        if (emp_id, project) not in timesheet_keys:
            flags.append("MISSING_TIMESHEET (no hours worked record found for this employee/project)")
        if project not in contract_projects:
            flags.append("MISSING_CONTRACT (no contract rules found for this project)")

        missing_rows.append({
            "Employee_ID":        emp_id,
            "Employee_Name":      f"ID {emp_id}",
            "Project":            project,
            "Hours_Worked":       None,
            "Max_Hours_Per_Week": None,
            "Contract_Rate":      None,
            "Hours_Billed":       row["Hours_Billed"],
            "Rate_Charged":       row["Rate_Charged"],
            "Flags":              "; ".join(flags),
            "Status":             "ERROR",
        })

    # Billing rows that DO have a timesheet match but are missing a contract
    matched_no_contract = billing[
        billing.apply(lambda r: (r["Employee_ID"], r["Project"]) in timesheet_keys, axis=1)
        & ~billing["Project"].isin(contract_projects)
    ]

    for _, row in matched_no_contract.iterrows():
        missing_rows.append({
            "Employee_ID":        row["Employee_ID"],
            "Employee_Name":      f"ID {row['Employee_ID']}",
            "Project":            row["Project"],
            "Hours_Worked":       None,
            "Max_Hours_Per_Week": None,
            "Contract_Rate":      None,
            "Hours_Billed":       row["Hours_Billed"],
            "Rate_Charged":       row["Rate_Charged"],
            "Flags":              "MISSING_CONTRACT (no contract rules found for this project)",
            "Status":             "ERROR",
        })

    merged = billing.merge(timesheet, on=["Employee_ID", "Project"])
    merged = merged.merge(contracts, on="Project")

    def detect_flags(row):
        flags = []
        if row["Rate_Charged"] != row["Rate_per_Hour"]:
            flags.append(f"RATE_MISMATCH (billed ${row['Rate_Charged']}/h, contract ${row['Rate_per_Hour']}/h)")
        if row["Hours_Billed"] > row["Hours_Worked"]:
            flags.append(f"OVERBILLING (billed {row['Hours_Billed']}h, worked {row['Hours_Worked']}h)")
        if row["Hours_Billed"] > row["Max_Hours_Per_Week"]:
            flags.append(f"CONTRACT_VIOLATION (billed {row['Hours_Billed']}h, max allowed {row['Max_Hours_Per_Week']}h)")
        return "; ".join(flags) if flags else "OK"

    merged["Flags"]  = merged.apply(detect_flags, axis=1)
    merged["Status"] = merged["Flags"].apply(lambda f: "OK" if f == "OK" else "ERROR")
    merged = merged.rename(columns={"Rate_per_Hour": "Contract_Rate"})

    result = merged[[
        "Employee_ID", "Employee_Name", "Project",
        "Hours_Worked", "Max_Hours_Per_Week", "Contract_Rate",
        "Hours_Billed", "Rate_Charged", "Flags", "Status"
    ]]

    if missing_rows:
        missing_df = pd.DataFrame(missing_rows)
        result = pd.concat([result, missing_df], ignore_index=True)

    return result

def save_report(result, output_path="output/validation_report.csv"):
    import os
    os.makedirs("output", exist_ok=True)
    result.to_csv(output_path, index=False)
    print(f"Report saved to {output_path}")