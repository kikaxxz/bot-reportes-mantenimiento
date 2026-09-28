from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def report_confirmation_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "Guardar",
                    callback_data="save_report"
                ),
                InlineKeyboardButton(
                    "Descartar",
                    callback_data="discard_report"
                ),
            ],
            [
                InlineKeyboardButton(
                    "Ver transcripción",
                    callback_data="show_transcription"
                ),
            ],
        ]
    )