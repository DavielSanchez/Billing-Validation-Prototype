from src.validator import load_data, validate_billing, save_report
from src.ai_explainer import explain_errors

timesheet, contracts, billing = load_data()
result = validate_billing(timesheet, contracts, billing)
print(result[["Employee_Name", "Project", "Status", "Flags"]])
save_report(result)

print("\n--- Explicaciones IA ---\n")
explanations = explain_errors(result)
for e in explanations:
    print(f"{e['Employee_Name']} ({e['Project']}): {e['AI_Explanation']}\n")
