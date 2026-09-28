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
    Convierte el reporte normal en HTML compatible con Telegram.

    Ejemplo:

    Área: Secado.

    se convierte en:

    <b>Área:</b>
    Secado.
    """

    output = []

    for raw_line in text.splitlines():
        line = raw_line.strip()

        if not line:
            continue

        # Actividad 1, Actividad 2, etc.
        if line.lower().startswith("actividad "):
            output.append(
                f"<b>{escape(line)}</b>"
            )
            continue

        formatted = False

        for label in REPORT_LABELS:
            prefix = f"{label}:"

            if line.startswith(prefix):
                value = line[len(prefix):].strip()

                if value:
                    output.append(
                        f"<b>{escape(prefix)}</b>\n"
                        f"{escape(value)}"
                    )
                else:
                    output.append(
                        f"<b>{escape(prefix)}</b>"
                    )

                formatted = True
                break

        if not formatted:
            output.append(
                escape(line)
            )

    return "\n\n".join(output)


def split_telegram_message(
    text: str,
    max_length: int = 3900
) -> list[str]:
    """
    Divide mensajes largos sin cortar párrafos innecesariamente.
    """

    paragraphs = text.split("\n\n")

    chunks = []
    current_chunk = ""

    for paragraph in paragraphs:

        candidate = (
            paragraph
            if not current_chunk
            else current_chunk + "\n\n" + paragraph
        )

        if len(candidate) <= max_length:
            current_chunk = candidate

        else:
            if current_chunk:
                chunks.append(current_chunk)

            if len(paragraph) <= max_length:
                current_chunk = paragraph

            else:
                # Caso extremo: párrafo individual demasiado largo.
                for i in range(0, len(paragraph), max_length):
                    chunks.append(
                        paragraph[i:i + max_length]
                    )

                current_chunk = ""

    if current_chunk:
        chunks.append(current_chunk)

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
        "Enviame una nota de voz describiendo los trabajos realizados.\n\n"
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
            "Enviame una nota de voz de Telegram."
        )
        return

    status_message = await message.reply_text(
        "Recibiendo audio..."
    )

    temp_path = None

    try:
        # Descargar nota de voz desde Telegram
        telegram_file = await voice.get_file()

        with NamedTemporaryFile(
            delete=False,
            suffix=".ogg"
        ) as temp_file:
            temp_path = Path(temp_file.name)

        await telegram_file.download_to_drive(
            custom_path=temp_path
        )

        # Transcripción original con Whisper Large V3
        await status_message.edit_text(
            "Transcribiendo audio..."
        )

        transcription_original = await asyncio.to_thread(
            transcribe_audio,
            temp_path
        )

        # Corrección técnica
        await status_message.edit_text(
            "Corrigiendo términos técnicos..."
        )

        transcription_clean = await asyncio.to_thread(
            clean_transcription,
            transcription_original
        )

        # Generación del informe con GPT-OSS 120B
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

        # Formato visual para Telegram
        telegram_report = format_report_for_telegram(
            final_report
        )

        # Guardar temporalmente hasta confirmar
        context.user_data["pending_report"] = {
            "transcription_original": transcription_original,
            "transcription_clean": transcription_clean,
            "report": report
        }

        await status_message.delete()

        # Dividir el mensaje si es muy largo
        chunks = split_telegram_message(
            telegram_report
        )

        for index, chunk in enumerate(chunks):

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

    # Mostrar transcripciones
    if query.data == "show_transcription":

        transcription = (
            "TRANSCRIPCIÓN ORIGINAL\n\n"
            + pending["transcription_original"]
            + "\n\n"
            + "TRANSCRIPCIÓN CORREGIDA\n\n"
            + pending["transcription_clean"]
        )

        chunks = split_telegram_message(
            transcription
        )

        for chunk in chunks:
            await query.message.reply_text(
                chunk
            )

        return

    # Descartar reporte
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

    # Guardar reporte
    if query.data == "save_report":

        user = update.effective_user

        await asyncio.to_thread(
            save_report,
            user.id,
            user.full_name,
            pending["transcription_original"],
            pending["transcription_clean"],
            pending["report"]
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