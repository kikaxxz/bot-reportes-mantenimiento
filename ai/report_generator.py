import json
from datetime import datetime
from zoneinfo import ZoneInfo

from groq import Groq

from config import GROQ_API_KEY, REPORT_MODEL
from ai.prompts import REPORT_SYSTEM_PROMPT


client = Groq(
    api_key=GROQ_API_KEY
)


NICARAGUA_TIMEZONE = ZoneInfo(
    "America/Managua"
)


def get_nicaragua_date():
    return datetime.now(
        NICARAGUA_TIMEZONE
    ).date()


def generate_report(
    transcription: str,
    reference_date=None
) -> dict:

    if reference_date is None:
        reference_date = get_nicaragua_date()

    user_prompt = f"""
FECHA DE REFERENCIA EN NICARAGUA:
{reference_date.isoformat()}

TRANSCRIPCIÓN:
{transcription}

Generá el reporte aplicando estrictamente todas las reglas indicadas.
Recordá que no podés agregar ningún hecho que no esté respaldado por
la transcripción.
"""

    response = client.chat.completions.create(
        model=REPORT_MODEL,
        messages=[
            {
                "role": "system",
                "content": REPORT_SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],
        response_format={
            "type": "json_object"
        },
        reasoning_effort="medium",
        temperature=0.0,
    )

    content = (
        response
        .choices[0]
        .message
        .content
    )

    if not content:
        raise RuntimeError(
            "Groq no devolvió contenido."
        )

    try:
        result = json.loads(
            content
        )

    except json.JSONDecodeError as error:
        raise RuntimeError(
            "Groq devolvió un JSON inválido."
        ) from error

    if "reporte_final" not in result:
        raise RuntimeError(
            "Groq no generó el campo reporte_final."
        )

    if not str(
        result["reporte_final"]
    ).strip():
        raise RuntimeError(
            "Groq generó un reporte_final vacío."
        )

    return result