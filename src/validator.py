import pandas as pd

def load_data():
    timesheet = pd.read_csv("data/timesheet.csv")
    contracts = pd.read_csv("data/contracts.csv")
    billing   = pd.read_csv("data/billing.csv")
    return timesheet, contracts, billing


def validate_billing(timesheet, contracts, billing):
    # Unimos billing con timesheet para tener horas trabajadas
    merged = billing.merge(timesheet, on=["Employee_ID", "Project"])
    
    # Unimos con contracts para tener tarifa y máximo de horas
    merged = merged.merge(contracts, on="Project")
    
    # Revisamos cada fila y acumulamos los errores encontrados
    def detect_flags(row):
        flags = []
        
        if row["Rate_Charged"] != row["Rate_per_Hour"]:
            flags.append(f"RATE_MISMATCH (cobrado ${row['Rate_Charged']}/h, contrato ${row['Rate_per_Hour']}/h)")
        
        if row["Hours_Billed"] > row["Hours_Worked"]:
            flags.append(f"OVERBILLING (facturado {row['Hours_Billed']}h, trabajado {row['Hours_Worked']}h)")
        
        if row["Hours_Billed"] > row["Max_Hours_Per_Week"]:
            flags.append(f"CONTRACT_VIOLATION (facturado {row['Hours_Billed']}h, máximo {row['Max_Hours_Per_Week']}h)")
        
        return "; ".join(flags) if flags else "OK"
    
    merged["Flags"]  = merged.apply(detect_flags, axis=1)
    merged["Status"] = merged["Flags"].apply(lambda f: "OK" if f == "OK" else "ERROR")
    
    return merged

def save_report(result, output_path="output/validation_report.csv"):
    result.to_csv(output_path, index=False)
    print(f"Reporte guardado en {output_path}")