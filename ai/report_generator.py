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


def format_date(
    date_value: str | None
) -> str | None:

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


def normalize_names(
    names: list[str]
) -> list[str]:

    result = []

    for name in names:
        clean_name = str(
            name
        ).strip()

        if (
            clean_name
            and clean_name not in result
        ):
            result.append(
                clean_name
            )

    return result


def same_workers(
    workers_a: list[str],
    workers_b: list[str]
) -> bool:

    a = {
        worker.casefold()
        for worker in normalize_names(
            workers_a
        )
    }

    b = {
        worker.casefold()
        for worker in normalize_names(
            workers_b
        )
    }

    return bool(a) and a == b


def join_names(
    names: list[str]
) -> str:

    clean_names = normalize_names(
        names
    )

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
        ", ".join(
            clean_names[:-1]
        )
        + " y "
        + clean_names[-1]
    )


def format_materials(
    materials: list[str]
) -> str:

    clean_materials = []

    for material in materials:

        clean_material = str(
            material
        ).strip()

        if (
            clean_material
            and clean_material
            not in clean_materials
        ):
            clean_materials.append(
                clean_material
            )

    if not clean_materials:
        return ""

    if len(clean_materials) == 1:
        return (
            clean_materials[0]
            + "."
        )

    if len(clean_materials) == 2:
        return (
            f"{clean_materials[0]} y "
            f"{clean_materials[1]}."
        )

    return (
        ", ".join(
            clean_materials[:-1]
        )
        + " y "
        + clean_materials[-1]
        + "."
    )


def add_section(
    lines: list[str],
    title: str,
    content: str | None
) -> None:

    if content is None:
        return

    content = str(
        content
    ).strip()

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

    # ==========================================
    # FECHA
    # ==========================================

    fecha = format_date(
        result.get(
            "fecha"
        )
    )

    if fecha:
        add_section(
            lines,
            "Fecha",
            fecha
        )

    # ==========================================
    # TRABAJADORES GENERALES
    # ==========================================

    general_workers = normalize_names(
        result.get(
            "trabajadores",
            []
        )
    )

    general_workers_text = join_names(
        general_workers
    )

    if general_workers_text:
        add_section(
            lines,
            "Trabajadores",
            general_workers_text
        )

    # ==========================================
    # ACTIVIDADES
    # ==========================================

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
        len(
            actividades_validas
        ) > 1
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

        # ======================================
        # TRABAJADORES DE LA ACTIVIDAD
        # ======================================

        activity_workers = normalize_names(
            actividad.get(
                "trabajadores",
                []
            )
        )

        # Solo mostramos trabajadores dentro
        # de la actividad si son distintos a
        # los trabajadores generales.
        #
        # Ejemplo:
        #
        # General:
        # Chele y Andy
        #
        # Actividad:
        # Chele y Andy
        #
        # -> No se repite.
        #
        # Pero:
        #
        # General:
        # Chele, Andy y Carlos
        #
        # Actividad:
        # Andy
        #
        # -> Sí se muestra.

        if (
            multiple_activities
            and activity_workers
            and not same_workers(
                activity_workers,
                general_workers
            )
        ):

            workers_text = join_names(
                activity_workers
            )

            add_section(
                lines,
                "Trabajadores",
                workers_text
            )

        # ======================================
        # ÁREA
        # ======================================

        add_section(
            lines,
            "Área",
            actividad.get(
                "area"
            )
        )

        # ======================================
        # EQUIPO
        # ======================================

        add_section(
            lines,
            "Equipo",
            actividad.get(
                "equipo"
            )
        )

        # ======================================
        # TRABAJO REALIZADO
        # ======================================

        add_section(
            lines,
            "Trabajo realizado",
            actividad.get(
                "trabajo_realizado"
            )
        )

        # ======================================
        # FALLA
        # ======================================

        add_section(
            lines,
            "Falla",
            actividad.get(
                "falla"
            )
        )

        # ======================================
        # SOLUCIÓN
        # ======================================

        add_section(
            lines,
            "Solución",
            actividad.get(
                "solucion"
            )
        )

        # ======================================
        # MANTENIMIENTO
        # ======================================

        add_section(
            lines,
            "Mantenimiento",
            actividad.get(
                "tipo_mantenimiento"
            )
        )

        # ======================================
        # MATERIALES
        # ======================================

        materials = actividad.get(
            "materiales",
            []
        )

        if not isinstance(
            materials,
            list
        ):
            materials = []

        materials_text = format_materials(
            materials
        )

        if materials_text:

            add_section(
                lines,
                "Materiales",
                materials_text
            )

        # ======================================
        # PENDIENTE
        # ======================================

        add_section(
            lines,
            "Pendiente",
            actividad.get(
                "pendiente"
            )
        )

        # ======================================
        # ESTADO
        # ======================================

        add_section(
            lines,
            "Estado",
            actividad.get(
                "estado"
            )
        )

        # ======================================
        # OBSERVACIONES
        # ======================================

        add_section(
            lines,
            "Observaciones",
            actividad.get(
                "observaciones"
            )
        )

    # Eliminar líneas vacías finales.
    while (
        lines
        and not lines[-1]
    ):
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

Extraé únicamente información respaldada por la transcripción.

Prestá especial atención a:

- autocorrecciones del hablante;
- continuidad del sujeto;
- qué trabajador realizó cada actividad;
- trabajos diferentes mencionados dentro del mismo audio;
- no confundir área con equipo;
- conservar cantidades;
- conservar pendientes completos;
- no inventar soluciones;
- no inventar resultados;
- no marcar equipos como operativos sin evidencia.

Si una oración continúa hablando de los mismos trabajadores que la oración
anterior y no aparece otro sujeto, mantené esos trabajadores en la nueva
actividad.
"""

    response = (
        client
        .chat
        .completions
        .create(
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

    # ==========================================
    # VALIDAR TRABAJADORES
    # ==========================================

    if not isinstance(
        result.get(
            "trabajadores"
        ),
        list
    ):
        result[
            "trabajadores"
        ] = []

    result[
        "trabajadores"
    ] = normalize_names(
        result[
            "trabajadores"
        ]
    )

    # ==========================================
    # VALIDAR ACTIVIDADES
    # ==========================================

    if not isinstance(
        result.get(
            "actividades"
        ),
        list
    ):

        result[
            "actividades"
        ] = []

    valid_activities = []

    for activity in result[
        "actividades"
    ]:

        if not isinstance(
            activity,
            dict
        ):
            continue

        workers = activity.get(
            "trabajadores",
            []
        )

        if not isinstance(
            workers,
            list
        ):
            workers = []

        activity[
            "trabajadores"
        ] = normalize_names(
            workers
        )

        materials = activity.get(
            "materiales",
            []
        )

        if not isinstance(
            materials,
            list
        ):
            materials = []

        activity[
            "materiales"
        ] = materials

        valid_activities.append(
            activity
        )

    result[
        "actividades"
    ] = valid_activities

    # ==========================================
    # FECHA
    # ==========================================

    if not result.get(
        "fecha"
    ):

        result[
            "fecha"
        ] = (
            reference_date
            .isoformat()
        )

    # ==========================================
    # CONSTRUIR REPORTE
    # ==========================================

    result[
        "reporte_final"
    ] = build_final_report(
        result
    )

    if not result[
        "reporte_final"
    ].strip():

        raise RuntimeError(
            "No fue posible generar el informe final."
        )

    return result