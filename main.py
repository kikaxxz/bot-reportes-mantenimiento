import os
import threading
import hmac
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from groq import RateLimitError

from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)
from ai.finance_gateway import MAX_AUDIO_BYTES, interpret_text, transcribe_audio

from config import TELEGRAM_BOT_TOKEN
from bot.handlers import (
    start,
    whoami,
    handle_voice,
    handle_callback,
)


class HealthHandler(BaseHTTPRequestHandler):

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

    def _respond_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        route = self.path.split("?", 1)[0]
        if route not in ("/v1/transcribe", "/v1/interpret"):
            self._respond_json(404, {"error": "not_found"})
            return

        expected = os.environ.get("FINANCE_GATEWAY_TOKEN", "")
        authorization = self.headers.get("Authorization", "")
        provided = authorization[7:] if authorization.startswith("Bearer ") else ""
        if len(expected) < 32:
            self._respond_json(503, {"error": "gateway_not_configured"})
            return
        if not hmac.compare_digest(provided, expected):
            self._respond_json(401, {"error": "unauthorized"})
            return

        raw_length = self.headers.get("Content-Length", "")
        if not raw_length.isdigit():
            self._respond_json(411, {"error": "content_length_required"})
            return
        length = int(raw_length)
        limit = MAX_AUDIO_BYTES if route == "/v1/transcribe" else 8192
        if length <= 0 or length > limit:
            self._respond_json(413 if length > limit else 400, {"error": "request_size_invalid"})
            return

        try:
            body = self.rfile.read(length)
            if route == "/v1/transcribe":
                text = transcribe_audio(body)
                self._respond_json(200, {"text": text})
                return

            payload = json.loads(body)
            if not isinstance(payload, dict):
                raise ValueError("payload_invalid")
            result = interpret_text(payload.get("text"), payload.get("context", ""))
            self._respond_json(200, {"interpretation": result})
        except RateLimitError:
            self._respond_json(429, {"error": "provider_rate_limited"})
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError, TypeError):
            self._respond_json(400, {"error": "request_invalid"})
        except Exception:
            # Never put request content, transcripts or model errors in logs.
            self._respond_json(502, {"error": "provider_unavailable"})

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
