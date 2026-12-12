import json
import os
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from unittest.mock import patch

os.environ.setdefault("TELEGRAM_BOT_TOKEN", "synthetic-test-token")
os.environ.setdefault("GROQ_API_KEY", "synthetic-test-key")

import main
from finanzas_gateway import http


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {"FINANCE_GATEWAY_TOKEN": "synthetic-gateway-token-123456789012345", "FINANCE_GROQ_ENABLED": "true"})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), main.HealthHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def test_maintenance_health_and_existing_get_are_preserved(self):
        for path in ("/", "/health"):
            with urllib.request.urlopen(self.base + path) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(response.read(), b"Bot de reportes activo")

    def test_unauthorized_post_never_uses_groq(self):
        request = urllib.request.Request(self.base + "/v1/transcribe", data=b"OggSsynthetic", method="POST")
        with patch.object(http, "transcribe_audio") as mocked:
            with self.assertRaises(urllib.error.HTTPError) as error:
                urllib.request.urlopen(request)
            self.assertEqual(error.exception.code, 401)
            mocked.assert_not_called()

    def test_finance_code_is_served_from_installed_submodule_package(self):
        token = os.environ["FINANCE_GATEWAY_TOKEN"]
        request = urllib.request.Request(self.base + "/v1/transcribe", data=b"OggSsynthetic", method="POST",
                                         headers={"Authorization": "Bearer " + token})
        with patch.object(http, "transcribe_audio", return_value="prueba sintética") as mocked:
            with urllib.request.urlopen(request) as response:
                self.assertEqual(json.load(response), {"text": "prueba sintética"})
            mocked.assert_called_once_with(b"OggSsynthetic")


if __name__ == "__main__":
    unittest.main()
