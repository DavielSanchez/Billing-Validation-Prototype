import pandas as pd
from src.validator import validate_billing, save_report
from src.ai_explainer import explain_errors

timesheet = pd.read_csv("data/timesheet.csv")
contracts = pd.read_csv("data/contracts.csv")
billing   = pd.read_csv("data/billing.csv")

result = validate_billing(timesheet, contracts, billing)
print(result[["Employee_Name", "Project", "Status", "Flags"]])
save_report(result)

print("\n--- AI Explanations ---\n")
explanations = explain_errors(result)
for e in explanations:
    print(f"{e['Employee_Name']} ({e['Project']}): {e['AI_Explanation']}\n")