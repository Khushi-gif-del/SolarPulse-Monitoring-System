import os
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

client = OpenAI(api_key=OPENAI_API_KEY)

def llm_response(query, context):

    system_prompt = f"""
You are SolarPulse AI, an expert solar plant assistant.

Use ONLY the data below to answer clearly.

Site Name: {context['site']}
Health Score: {context['health_score']} ({context['health_status']})
Risk Level: {context['risk']}
Maintenance Status: {context['maintenance']}
Average Performance Ratio: {context['avg_pr']}
Average Voltage: {context['voltage_avg']}

Explain simply unless asked for technical detail.
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": query}
        ],
        temperature=0.4
    )

    return response.choices[0].message.content