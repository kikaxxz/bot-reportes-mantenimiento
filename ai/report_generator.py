import json
from datetime import date

from groq import Groq

from config import GROQ_API_KEY, REPORT_MODEL
from ai.prompts import REPORT_SYSTEM_PROMPT

client = Groq(api_key=GROQ_API_KEY)


def generate_report(transcription: str, reference_date: date | None = None) -> dict:
    reference_date = reference_date or date.today()

    user_prompt = f"""
FECHA DE REFERENCIA: {reference_date.isoformat()}

TRANSCRIPCIÓN ORIGINAL:
{transcription}

Procesa la transcripción siguiendo estrictamente las instrucciones del sistema.
"""

    response = client.chat.completions.create(
        model=REPORT_MODEL,
        messages=[
            {
                "role": "system",
                "content": REPORT_SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": user_prompt,
            },
        ],
        response_format={
            "type": "json_object"
        },
        reasoning_effort="low",
        temperature=0.2,
    )

    content = response.choices[0].message.content

    if not content:
        raise RuntimeError("Groq no devolvió contenido.")

    result = json.loads(content)

    if "reporte_final" not in result:
        raise RuntimeError(
            "Groq respondió correctamente, pero no generó el campo reporte_final."
        )

    return result