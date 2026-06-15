from google import genai
import os
from dotenv import load_dotenv

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

def explain_errors(result):
    errors = result[result["Status"] == "ERROR"]
    explanations = []

    for _, row in errors.iterrows():
        prompt = f"""
Eres un experto en facturación. Analiza este error y sugiere una acción correctiva:

Empleado: {row['Employee_Name']}
Proyecto: {row['Project']}
Horas trabajadas: {row['Hours_Worked']}
Horas facturadas: {row['Hours_Billed']}
Tarifa del contrato: ${row['Rate_per_Hour']}/h
Tarifa cobrada: ${row['Rate_Charged']}/h
Máximo horas permitidas: {row['Max_Hours_Per_Week']}
Errores detectados: {row['Flags']}

Responde en máximo 3 oraciones.
"""
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        explanations.append({
            "Employee_Name": row["Employee_Name"],
            "Project": row["Project"],
            "Flags": row["Flags"],
            "AI_Explanation": response.text
        })

    return explanations