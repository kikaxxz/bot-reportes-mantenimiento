import asyncio
from html import escape
from pathlib import Path
from tempfile import NamedTemporaryFile

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

from config import ALLOWED_TELEGRAM_IDS
from ai.transcription import transcribe_audio
from ai.transcription_cleanup import clean_transcription
from ai.report_generator import generate_report
from storage.repository import save_report
from bot.keyboards import report_confirmation_keyboard


REPORT_LABELS = {
    "Fecha",
    "Trabajadores",
    "Área",
    "Equipo",
    "Trabajo realizado",
    "Falla",
    "Solución",
    "Mantenimiento",
    "Materiales",
    "Pendiente",
    "Observaciones",
    "Estado",
}


def is_allowed(update: Update) -> bool:
    user = update.effective_user

    if user is None:
        return False

    return (
        not ALLOWED_TELEGRAM_IDS
        or user.id in ALLOWED_TELEGRAM_IDS
    )


def format_report_for_telegram(text: str) -> str:
    """
    Convierte el reporte a HTML compatible con Telegram.

    Formato resultante:

    Área:
    Trillo

    Equipo:
    Elevador 2

    Es decir:
    - encabezado en negrita;
    - contenido inmediatamente debajo;
    - una línea vacía únicamente antes del siguiente apartado.
    """

    raw_lines = text.splitlines()

    # Eliminar líneas vacías originales.
    lines = [
        line.strip()
        for line in raw_lines
        if line.strip()
    ]

    blocks = []

    index = 0

    while index < len(lines):
        line = lines[index]

        # ==========================================
        # ACTIVIDAD 1, ACTIVIDAD 2, ETC.
        # ==========================================

        if line.lower().startswith("actividad "):
            blocks.append(
                f"<b>{escape(line)}</b>"
            )

            index += 1
            continue

        # ==========================================
        # ENCABEZADOS
        # ==========================================

        matched_label = None

        for label in REPORT_LABELS:
            prefix = f"{label}:"

            if line == prefix or line.startswith(prefix):
                matched_label = label
                break

        if matched_label is not None:
            prefix = f"{matched_label}:"

            # Caso:
            #
            # Área: Secado
            #
            # Todo viene en una sola línea.
            inline_value = line[len(prefix):].strip()

            if inline_value:
                blocks.append(
                    f"<b>{escape(prefix)}</b>\n"
                    f"{escape(inline_value)}"
                )

                index += 1
                continue

            # Caso:
            #
            # Área:
            # Secado
            #
            # El contenido viene en la siguiente línea.
            if index + 1 < len(lines):
                next_line = lines[index + 1]

                # Comprobar que la siguiente línea no sea
                # otro encabezado ni "Actividad X".
                next_is_heading = False

                if next_line.lower().startswith("actividad "):
                    next_is_heading = True

                else:
                    for label in REPORT_LABELS:
                        if next_line.startswith(
                            f"{label}:"
                        ):
                            next_is_heading = True
                            break

                if not next_is_heading:
                    blocks.append(
                        f"<b>{escape(prefix)}</b>\n"
                        f"{escape(next_line)}"
                    )

                    index += 2
                    continue

            # Encabezado sin contenido.
            blocks.append(
                f"<b>{escape(prefix)}</b>"
            )

            index += 1
            continue

        # ==========================================
        # TEXTO NORMAL
        # ==========================================

        blocks.append(
            escape(line)
        )

        index += 1

    # Dos saltos únicamente entre bloques.
    return "\n\n".join(blocks)


def split_telegram_message(
    text: str,
    max_length: int = 3900
) -> list[str]:
    """
    Divide mensajes demasiado largos intentando
    respetar los bloques y apartados del reporte.
    """

    blocks = text.split("\n\n")

    chunks = []
    current_chunk = ""

    for block in blocks:
        candidate = (
            block
            if not current_chunk
            else current_chunk + "\n\n" + block
        )

        if len(candidate) <= max_length:
            current_chunk = candidate

        else:
            if current_chunk:
                chunks.append(
                    current_chunk
                )

            if len(block) <= max_length:
                current_chunk = block

            else:
                # Caso extremo: un bloque individual
                # supera el máximo de Telegram.
                for i in range(
                    0,
                    len(block),
                    max_length
                ):
                    chunks.append(
                        block[i:i + max_length]
                    )

                current_chunk = ""

    if current_chunk:
        chunks.append(
            current_chunk
        )

    return chunks


async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> None:

    if not is_allowed(update):
        await update.effective_message.reply_text(
            "No estás autorizado para utilizar este bot."
        )
        return

    await update.effective_message.reply_text(
        "Bot de Reportes de Mantenimiento\n\n"
        "Envíame una nota de voz describiendo los trabajos realizados.\n\n"
        "Organizaré la información y generaré un texto técnico "
        "listo para utilizar en el informe."
    )


async def whoami(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> None:

    user = update.effective_user

    await update.effective_message.reply_text(
        f"Nombre: {user.full_name}\n"
        f"Telegram ID: {user.id}"
    )


async def handle_voice(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> None:

    if not is_allowed(update):
        await update.effective_message.reply_text(
            "No estás autorizado para utilizar este bot."
        )
        return

    message = update.effective_message
    voice = message.voice

    if voice is None:
        await message.reply_text(
            "Envíame una nota de voz de Telegram."
        )
        return

    status_message = await message.reply_text(
        "Recibiendo audio..."
    )

    temp_path = None

    try:
        # ==========================================
        # DESCARGAR AUDIO
        # ==========================================

        telegram_file = await voice.get_file()

        with NamedTemporaryFile(
            delete=False,
            suffix=".ogg"
        ) as temp_file:

            temp_path = Path(
                temp_file.name
            )

        await telegram_file.download_to_drive(
            custom_path=temp_path
        )

        # ==========================================
        # TRANSCRIPCIÓN
        # ==========================================

        await status_message.edit_text(
            "Transcribiendo audio..."
        )

        transcription_original = (
            await asyncio.to_thread(
                transcribe_audio,
                temp_path
            )
        )

        # ==========================================
        # CORRECCIÓN TÉCNICA
        # ==========================================

        await status_message.edit_text(
            "Corrigiendo términos técnicos..."
        )

        transcription_clean = (
            await asyncio.to_thread(
                clean_transcription,
                transcription_original
            )
        )

        # ==========================================
        # GENERAR INFORME
        # ==========================================

        await status_message.edit_text(
            "Redactando informe..."
        )

        report = await asyncio.to_thread(
            generate_report,
            transcription_clean
        )

        final_report = report.get(
            "reporte_final",
            ""
        ).strip()

        if not final_report:
            raise RuntimeError(
                "El modelo no generó el informe final."
            )

        # ==========================================
        # FORMATO TELEGRAM
        # ==========================================

        telegram_report = (
            format_report_for_telegram(
                final_report
            )
        )

        # ==========================================
        # GUARDAR TEMPORALMENTE
        # ==========================================

        context.user_data[
            "pending_report"
        ] = {
            "transcription_original":
                transcription_original,

            "transcription_clean":
                transcription_clean,

            "report":
                report
        }

        await status_message.delete()

        # ==========================================
        # DIVIDIR SI ES MUY LARGO
        # ==========================================

        chunks = split_telegram_message(
            telegram_report
        )

        for index, chunk in enumerate(
            chunks
        ):

            keyboard = None

            if index == len(chunks) - 1:
                keyboard = (
                    report_confirmation_keyboard()
                )

            await message.reply_text(
                chunk,
                reply_markup=keyboard,
                parse_mode=ParseMode.HTML
            )

    except Exception as error:

        try:
            await status_message.edit_text(
                "Ocurrió un error procesando el audio.\n\n"
                f"{type(error).__name__}: {error}"
            )

        except Exception:
            await message.reply_text(
                "Ocurrió un error procesando el audio."
            )

    finally:

        if (
            temp_path is not None
            and temp_path.exists()
        ):
            temp_path.unlink(
                missing_ok=True
            )


async def handle_callback(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> None:

    query = update.callback_query

    await query.answer()

    pending = context.user_data.get(
        "pending_report"
    )

    if pending is None:
        await query.message.reply_text(
            "No hay ningún reporte pendiente."
        )
        return

    # ==============================================
    # VER TRANSCRIPCIÓN
    # ==============================================

    if query.data == "show_transcription":

        transcription = (
            "TRANSCRIPCIÓN ORIGINAL\n\n"
            + pending[
                "transcription_original"
            ]
            + "\n\n"
            + "TRANSCRIPCIÓN CORREGIDA\n\n"
            + pending[
                "transcription_clean"
            ]
        )

        chunks = split_telegram_message(
            transcription
        )

        for chunk in chunks:
            await query.message.reply_text(
                chunk
            )

        return

    # ==============================================
    # DESCARTAR
    # ==============================================

    if query.data == "discard_report":

        context.user_data.pop(
            "pending_report",
            None
        )

        await query.edit_message_reply_markup(
            reply_markup=None
        )

        await query.message.reply_text(
            "Reporte descartado."
        )

        return

    # ==============================================
    # GUARDAR
    # ==============================================

    if query.data == "save_report":

        user = update.effective_user

        await asyncio.to_thread(
            save_report,
            user.id,
            user.full_name,
            pending[
                "transcription_original"
            ],
            pending[
                "transcription_clean"
            ],
            pending[
                "report"
            ]
        )

        context.user_data.pop(
            "pending_report",
            None
        )

        await query.edit_message_reply_markup(
            reply_markup=None
        )

        await query.message.reply_text(
            "Reporte guardado correctamente."
        )