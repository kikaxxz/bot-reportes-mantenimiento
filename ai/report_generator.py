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


def format_date(date_value: str | None) -> str | None:
    if not date_value:
        return None

    try:
        parsed = datetime.strptime(
            date_value,
            "%Y-%m-%d"
        )

        return parsed.strftime(
            "%d/%m/%Y"
        )

    except ValueError:
        return date_value


def join_names(names: list[str]) -> str:
    clean_names = [
        str(name).strip()
        for name in names
        if str(name).strip()
    ]

    if not clean_names:
        return ""

    if len(clean_names) == 1:
        return clean_names[0]

    if len(clean_names) == 2:
        return (
            f"{clean_names[0]} y "
            f"{clean_names[1]}"
        )

    return (
        ", ".join(clean_names[:-1])
        + " y "
        + clean_names[-1]
    )


def format_materials(
    materials: list[str]
) -> str:
    clean_materials = [
        str(material).strip()
        for material in materials
        if str(material).strip()
    ]

    if not clean_materials:
        return ""

    if len(clean_materials) == 1:
        return clean_materials[0] + "."

    if len(clean_materials) == 2:
        return (
            f"{clean_materials[0]} y "
            f"{clean_materials[1]}."
        )

    return (
        ", ".join(clean_materials[:-1])
        + " y "
        + clean_materials[-1]
        + "."
    )


def add_section(
    lines: list[str],
    title: str,
    content: str | None
):
    if content is None:
        return

    content = str(content).strip()

    if not content:
        return

    lines.append(
        f"{title}:"
    )

    lines.append(
        content
    )

    lines.append("")


def build_final_report(
    result: dict
) -> str:

    lines = []

    # ==============================
    # FECHA
    # ==============================

    fecha = format_date(
        result.get("fecha")
    )

    if fecha:
        add_section(
            lines,
            "Fecha",
            fecha
        )

    # ==============================
    # TRABAJADORES GENERALES
    # ==============================

    trabajadores = result.get(
        "trabajadores",
        []
    )

    trabajadores_text = join_names(
        trabajadores
    )

    if trabajadores_text:
        add_section(
            lines,
            "Trabajadores",
            trabajadores_text
        )

    # ==============================
    # ACTIVIDADES
    # ==============================

    actividades = result.get(
        "actividades",
        []
    )

    actividades_validas = [
        actividad
        for actividad in actividades
        if isinstance(
            actividad,
            dict
        )
    ]

    multiple_activities = (
        len(actividades_validas) > 1
    )

    for index, actividad in enumerate(
        actividades_validas,
        start=1
    ):

        if multiple_activities:
            lines.append(
                f"Actividad {index}"
            )

            lines.append("")

        # Trabajadores por actividad
        activity_workers = actividad.get(
            "trabajadores",
            []
        )

        workers_text = join_names(
            activity_workers
        )

        if multiple_activities and workers_text:
            add_section(
                lines,
                "Trabajadores",
                workers_text
            )

        # Área
        add_section(
            lines,
            "Área",
            actividad.get(
                "area"
            )
        )

        # Equipo
        add_section(
            lines,
            "Equipo",
            actividad.get(
                "equipo"
            )
        )

        # Trabajo realizado
        add_section(
            lines,
            "Trabajo realizado",
            actividad.get(
                "trabajo_realizado"
            )
        )

        # Falla
        add_section(
            lines,
            "Falla",
            actividad.get(
                "falla"
            )
        )

        # Solución
        add_section(
            lines,
            "Solución",
            actividad.get(
                "solucion"
            )
        )

        # Mantenimiento
        add_section(
            lines,
            "Mantenimiento",
            actividad.get(
                "tipo_mantenimiento"
            )
        )

        # Materiales
        materials = actividad.get(
            "materiales",
            []
        )

        materials_text = format_materials(
            materials
        )

        if materials_text:
            add_section(
                lines,
                "Materiales",
                materials_text
            )

        # Pendiente
        add_section(
            lines,
            "Pendiente",
            actividad.get(
                "pendiente"
            )
        )

        # Estado
        add_section(
            lines,
            "Estado",
            actividad.get(
                "estado"
            )
        )

        # Observaciones
        add_section(
            lines,
            "Observaciones",
            actividad.get(
                "observaciones"
            )
        )

    # Quitar líneas vacías sobrantes
    while lines and not lines[-1]:
        lines.pop()

    return "\n".join(
        lines
    )


def generate_report(
    transcription: str,
    reference_date=None
) -> dict:

    if reference_date is None:
        reference_date = (
            get_nicaragua_date()
        )

    user_prompt = f"""
FECHA DE REFERENCIA EN NICARAGUA:
{reference_date.isoformat()}

TRANSCRIPCIÓN:
{transcription}

Extraé únicamente la información respaldada por la transcripción.

Recordá:
- respetar autocorrecciones;
- separar trabajos distintos;
- no confundir área con equipo;
- conservar cantidades;
- conservar pendientes completos;
- no inventar soluciones ni resultados;
- identificar qué trabajador realizó cada actividad cuando sea posible.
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

    # Asegurar estructura mínima
    if not isinstance(
        result.get("trabajadores"),
        list
    ):
        result["trabajadores"] = []

    if not isinstance(
        result.get("actividades"),
        list
    ):
        result["actividades"] = []

    # La fecha de referencia prevalece si
    # el modelo por alguna razón no genera fecha.
    if not result.get("fecha"):
        result["fecha"] = (
            reference_date.isoformat()
        )

    # Crear el informe de manera determinística.
    result["reporte_final"] = (
        build_final_report(
            result
        )
    )

    if not result[
        "reporte_final"
    ].strip():

        raise RuntimeError(
            "No fue posible generar el informe final."
        )

    return result