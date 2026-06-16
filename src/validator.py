import pandas as pd

def validate_billing(timesheet, contracts, billing):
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
    return merged[[
        "Employee_ID", "Employee_Name", "Project",
        "Hours_Worked", "Max_Hours_Per_Week", "Contract_Rate",
        "Hours_Billed", "Rate_Charged", "Flags", "Status"
    ]]

def save_report(result, output_path="output/validation_report.csv"):
    import os
    os.makedirs("output", exist_ok=True)
    result.to_csv(output_path, index=False)
    print(f"Report saved to {output_path}")