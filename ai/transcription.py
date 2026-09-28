from pathlib import Path
from groq import Groq

from config import GROQ_API_KEY, TRANSCRIPTION_MODEL

client = Groq(api_key=GROQ_API_KEY)


TECHNICAL_CONTEXT = """
Contexto: mantenimiento industrial y electromecánico.

Términos frecuentes:
guardamotor, contactor, relé, bobina, motor trifásico, fase, neutro,
PLC, sensor inductivo, selector, elevador, secado, arrancador suave,
variador de frecuencia, breaker, contactor auxiliar, tablero eléctrico,
motorreductor, termomagnético, sobrecarga, amperaje, voltaje,
mantenimiento preventivo, mantenimiento correctivo, diagnóstico.

Transcribir literalmente en español técnico.
No sustituir "guardamotor" por "cuarto motor".
"""


def transcribe_audio(audio_path: Path) -> str:
    with audio_path.open("rb") as audio_file:
        transcription = client.audio.transcriptions.create(
            file=(audio_path.name, audio_file.read()),
            model=TRANSCRIPTION_MODEL,
            language="es",
            response_format="json",
            temperature=0.0,
            prompt=TECHNICAL_CONTEXT,
        )

    text = getattr(transcription, "text", None)

    if not text:
        raise RuntimeError(
            "Groq no devolvió una transcripción válida."
        )

    return text.strip()