import os
import time
from google import genai
from dotenv import load_dotenv

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

MODELS = [
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-flash-latest",
    "gemini-2.5-flash-lite",
]

PROMPT_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "prompts", "system_prompt.txt")

with open(PROMPT_PATH, "r", encoding="utf-8") as f:
    SYSTEM_PROMPT = f.read()

def call_gemini(user_prompt):
    last_error = None
    for model in MODELS:
        try:
            response = client.models.generate_content(
                model=model,
                contents=f"{SYSTEM_PROMPT}\n\n---\n\n{user_prompt}"
            )
            return response.text
        except Exception as e:
            last_error = e
            time.sleep(1)
            continue
    raise Exception(f"All models failed. Last error: {last_error}")

def explain_errors(result):
    errors = result[result["Status"] == "ERROR"]
    explanations = []

    for _, row in errors.iterrows():
        user_prompt = f"""Billing discrepancy detected:

Employee: {row['Employee_Name']}
Project: {row['Project']}
Hours Worked: {row['Hours_Worked']}
Hours Billed: {row['Hours_Billed']}
Contract Rate: ${row['Contract_Rate']}/h
Rate Charged: ${row['Rate_Charged']}/h
Max Hours Allowed: {row['Max_Hours_Per_Week']}
Errors Detected: {row['Flags']}

Analyze this discrepancy and provide corrective guidance."""

        explanation = call_gemini(user_prompt)
        explanations.append({
            "Employee_Name": row["Employee_Name"],
            "Project": row["Project"],
            "Flags": row["Flags"],
            "AI_Explanation": explanation
        })
        time.sleep(2)

    return explanations