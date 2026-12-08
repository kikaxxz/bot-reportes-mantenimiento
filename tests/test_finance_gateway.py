import json
import os
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault("TELEGRAM_BOT_TOKEN", "synthetic-test-token")
os.environ.setdefault("GROQ_API_KEY", "synthetic-test-key")

from ai.finance_gateway import interpret_text, transcribe_audio
import main


class GatewayTests(unittest.TestCase):
    def test_transcription_uses_ogg_bytes_and_spanish(self):
        mock = Mock()
        mock.audio.transcriptions.create.return_value = SimpleNamespace(text="prueba sintética")
        self.assertEqual(transcribe_audio(b"synthetic-audio", mock), "prueba sintética")
        kwargs = mock.audio.transcriptions.create.call_args.kwargs
        self.assertEqual(kwargs["file"], ("voice.ogg", b"synthetic-audio", "audio/ogg"))
        self.assertEqual(kwargs["language"], "es")
        self.assertIn("NIO", kwargs["prompt"])

    def test_transcription_rejects_over_limit_without_provider_call(self):
        mock = Mock()
        with self.assertRaises(ValueError):
            transcribe_audio(b"x" * (20 * 1024 * 1024 + 1), mock)
        mock.audio.transcriptions.create.assert_not_called()

    def test_interpretation_returns_structured_account_proposal(self):
        proposal = {"intent": "account_create", "items": [], "account": {"name": "Prueba sintética", "openingBalance": "100", "currency": "NIO"}}
        mock = Mock()
        mock.chat.completions.create.return_value = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(proposal)))])
        self.assertEqual(interpret_text("crear cuenta sintética", groq_client=mock), proposal)
        self.assertEqual(mock.chat.completions.create.call_args.kwargs["response_format"], {"type": "json_object"})

    def test_interpretation_rejects_long_input_before_provider_call(self):
        mock = Mock()
        with self.assertRaises(ValueError):
            interpret_text("x" * 4001, groq_client=mock)
        mock.chat.completions.create.assert_not_called()

    def test_http_health_and_gateway_authorization(self):
        os.environ["FINANCE_GATEWAY_TOKEN"] = "synthetic-service-token-value-1234567890"
        server = ThreadingHTTPServer(("127.0.0.1", 0), main.HealthHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_address[1]}"
        try:
            with urllib.request.urlopen(f"{base}/health") as response:
                self.assertEqual(response.status, 200)
            request = urllib.request.Request(f"{base}/v1/transcribe", data=b"synthetic", headers={"Content-Type": "audio/ogg"}, method="POST")
            with self.assertRaises(urllib.error.HTTPError) as error:
                urllib.request.urlopen(request)
            self.assertEqual(error.exception.code, 401)
        finally:
            os.environ.pop("FINANCE_GATEWAY_TOKEN", None)
            server.shutdown()
            server.server_close()

    def test_http_transcription_requires_token_and_returns_only_text(self):
        os.environ["FINANCE_GATEWAY_TOKEN"] = "synthetic-gateway-token-value-1234567890"
        server = ThreadingHTTPServer(("127.0.0.1", 0), main.HealthHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        request = urllib.request.Request(
            f"http://127.0.0.1:{server.server_address[1]}/v1/transcribe",
            data=b"synthetic",
            headers={"Content-Type": "audio/ogg", "Authorization": "Bearer synthetic-gateway-token-value-1234567890"},
            method="POST",
        )
        try:
            with patch.object(main, "transcribe_audio", return_value="prueba sintética") as mocked:
                with urllib.request.urlopen(request) as response:
                    self.assertEqual(json.loads(response.read()), {"text": "prueba sintética"})
                mocked.assert_called_once_with(b"synthetic")
        finally:
            os.environ.pop("FINANCE_GATEWAY_TOKEN", None)
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
