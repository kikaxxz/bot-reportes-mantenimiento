import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)
from finanzas_gateway.http import FinanceGatewayMixin

from config import TELEGRAM_BOT_TOKEN
from bot.handlers import (
    start,
    whoami,
    handle_voice,
    handle_callback,
)


class HealthHandler(FinanceGatewayMixin, BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path in ("/", "/health"):
            self.send_response(200)
            self.send_header(
                "Content-Type",
                "text/plain; charset=utf-8"
            )
            self.end_headers()
            self.wfile.write(
                b"Bot de reportes activo"
            )
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        # Evita llenar los logs con los pings
        # de cron-job.org.
        return


def run_health_server():
    port = int(
        os.environ.get(
            "PORT",
            "10000"
        )
    )

    server = ThreadingHTTPServer(
        ("0.0.0.0", port),
        HealthHandler
    )

    print(
        f"Servidor HTTP activo en puerto {port}."
    )

    server.serve_forever()


def main():
    # Render necesita detectar un servidor
    # escuchando en el puerto indicado.
    health_thread = threading.Thread(
        target=run_health_server,
        daemon=True
    )

    health_thread.start()

    # Bot de Telegram
    app = (
        Application
        .builder()
        .token(TELEGRAM_BOT_TOKEN)
        .build()
    )

    app.add_handler(
        CommandHandler(
            "start",
            start
        )
    )

    app.add_handler(
        CommandHandler(
            "id",
            whoami
        )
    )

    app.add_handler(
        MessageHandler(
            filters.VOICE,
            handle_voice
        )
    )

    app.add_handler(
        CallbackQueryHandler(
            handle_callback
        )
    )

    print(
        "Bot de Telegram iniciado correctamente."
    )

    print(
        "Presiona Ctrl+C para detenerlo."
    )

    app.run_polling(
        drop_pending_updates=True
    )


if __name__ == "__main__":
    main()
