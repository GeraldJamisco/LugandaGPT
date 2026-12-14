"""Tests for the localhost inference facade. No real Sunbird request is made."""

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from types import SimpleNamespace

from inference.server import (
    InferenceService,
    ValidationError,
    create_server,
    load_dotenv,
    main,
)
from sunbird_api import ApiError, BudgetGuardError


def fake_result(text):
    return SimpleNamespace(text=text, model="fake-model", finish_reason="stop")


class FakeClient:
    def __init__(self, error=None):
        self.error = error
        self.chat_calls = []
        self.translate_calls = []
        self.transcribe_calls = []
        self.synthesize_calls = []

    def chat(self, messages, **kwargs):
        self.chat_calls.append({"messages": messages, "kwargs": kwargs})
        if self.error is not None:
            raise self.error
        return fake_result("Wasuze otya")

    def translate(self, text, **kwargs):
        self.translate_calls.append({"text": text, "kwargs": kwargs})
        if self.error is not None:
            raise self.error
        return fake_result("Oli otya")

    def transcribe_audio(self, audio_bytes, **kwargs):
        self.transcribe_calls.append({"audio": audio_bytes, "kwargs": kwargs})
        if self.error is not None:
            raise self.error
        return "Oli otya"

    def synthesize_speech(self, text, **kwargs):
        self.synthesize_calls.append({"text": text, "kwargs": kwargs})
        if self.error is not None:
            raise self.error
        return b"FAKEAUDIO", "audio/mpeg"


class InferenceServerTests(unittest.TestCase):
    def setUp(self):
        self.fake = FakeClient()
        self.server = create_server(
            "127.0.0.1", 0, InferenceService(self.fake)
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_address[1]}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def request(self, method, path, body=None, raw=None, headers=None, parse_json=True):
        data = raw
        if body is not None:
            data = json.dumps(body).encode("utf-8")
        request_headers = {"Content-Type": "application/json"}
        if headers:
            request_headers.update(headers)
        req = urllib.request.Request(
            self.base_url + path,
            data=data,
            method=method,
            headers=request_headers,
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as response:
                payload = response.read()
                if parse_json:
                    return response.status, json.loads(payload.decode("utf-8"))
                return response.status, payload, response.headers.get_content_type()
        except urllib.error.HTTPError as exc:
            payload = exc.read()
            if parse_json:
                return exc.code, json.loads(payload.decode("utf-8"))
            return exc.code, payload, exc.headers.get_content_type()

    def test_health(self):
        status, payload = self.request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["backend"], "sunbird")
        self.assertIn("credentials_configured", payload)
        self.assertEqual(self.fake.chat_calls, [])

    def test_load_dotenv_mixed_case_key_satisfies_uppercase_lookup(self):
        import os
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text(
                'sunbird_API_TOKEN="mixed-case-token"\nOTHER=1\n# comment\n',
                encoding="utf-8",
            )
            with mock.patch.dict(os.environ, {}, clear=True):
                loaded = load_dotenv(env_file)
                self.assertEqual(loaded, env_file)
                self.assertEqual(
                    os.environ.get("SUNBIRD_API_TOKEN"), "mixed-case-token"
                )
                self.assertEqual(
                    os.environ.get("sunbird_API_TOKEN"), "mixed-case-token"
                )

    def test_load_dotenv_does_not_override_existing_value(self):
        import os
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text("SUNBIRD_API_TOKEN=file-value\n", encoding="utf-8")
            with mock.patch.dict(
                os.environ, {"SUNBIRD_API_TOKEN": "env-value"}, clear=True
            ):
                load_dotenv(env_file)
                self.assertEqual(os.environ["SUNBIRD_API_TOKEN"], "env-value")

    def test_index_has_health_badge_error_banner_and_mime_picker(self):
        status, payload, _ = self.request("GET", "/", parse_json=False)
        self.assertEqual(status, 200)
        html = payload.decode("utf-8")
        for needle in (
            'id="health-badge"',
            'id="error-banner"',
            "Backend offline",
            "showErrorBanner",
            "audio/webm;codecs=opus",
            "audio/mp4",
            "pickRecorderMime",
            "Recording too short",
            "checkHealth()",
        ):
            self.assertIn(needle, html)

    def test_transcribe_accepts_mp4_upload_type(self):
        status, payload = self.request(
            "POST",
            "/transcribe",
            raw=b"fake-mp4-audio",
            headers={"Content-Type": "audio/mp4", "X-Filename": "voice.m4a"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["text"], "Oli otya")
        call = self.fake.transcribe_calls[0]
        self.assertEqual(call["kwargs"]["content_type"], "audio/mp4")
        self.assertEqual(call["kwargs"]["filename"], "voice.m4a")

    def test_chat_general_is_default_and_luganda_first(self):
        status, payload = self.request(
            "POST", "/chat", {"message": "Oli otya? Oui oui"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["reply"], "Wasuze otya")
        self.assertEqual(payload["mode"], "general")
        self.assertEqual(payload["model"], "fake-model")
        call = self.fake.chat_calls[0]
        self.assertEqual(call["kwargs"]["purpose"], "inference:general")
        self.assertEqual(call["messages"][0]["role"], "system")
        self.assertIn("Respond in Luganda", call["messages"][0]["content"])
        self.assertIn("do not know", call["messages"][0]["content"])
        self.assertEqual(call["messages"][-1]["content"], "Oli otya? Oui oui")

    def test_chat_translate_draft_mode_and_history(self):
        history = [
            {"role": "user", "content": "Nsaba email."},
            {"role": "assistant", "content": "Tukole ku email."},
        ]
        status, payload = self.request(
            "POST",
            "/chat",
            {
                "message": "Ntegeza nti nja ku Lwokuna.",
                "mode": "translate_draft",
                "history": history,
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["mode"], "translate_draft")
        call = self.fake.chat_calls[0]
        self.assertEqual(call["kwargs"]["purpose"], "inference:translate_draft")
        self.assertIn("translation and drafting", call["messages"][0]["content"])
        self.assertEqual(call["messages"][1:-1], history)

    def test_chat_explainer_embeds_verified_context(self):
        context = "Verified fact: beans are planted at the start of the rains."
        status, payload = self.request(
            "POST",
            "/chat",
            {
                "message": "Lwaki ensigo zisibwa?",
                "mode": "explainer",
                "context": context,
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["mode"], "explainer")
        system = self.fake.chat_calls[0]["messages"][0]["content"]
        self.assertIn(context, system)
        self.assertIn("Use only the verified reference text", system)

    def test_chat_explainer_without_context_forbids_invention(self):
        status, _ = self.request(
            "POST", "/chat", {"message": "Nnyonyola ku magezi.", "mode": "explainer"}
        )
        self.assertEqual(status, 200)
        system = self.fake.chat_calls[0]["messages"][0]["content"]
        self.assertIn("No verified reference was supplied", system)

    def test_translate_english_to_luganda_uses_client_translate(self):
        status, payload = self.request("POST", "/translate", {"text": "How are you?"})
        self.assertEqual(status, 200)
        self.assertEqual(payload["translation"], "Oli otya")
        self.assertEqual(payload["source_language"], "eng")
        self.assertEqual(payload["target_language"], "lug")
        self.assertEqual(self.fake.translate_calls[0]["text"], "How are you?")
        self.assertEqual(self.fake.chat_calls, [])

    def test_translate_luganda_to_english_falls_back_to_chat(self):
        status, payload = self.request(
            "POST",
            "/translate",
            {"text": "Oli otya?", "source_language": "lug", "target_language": "en"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["source_language"], "lug")
        self.assertEqual(payload["target_language"], "eng")
        self.assertEqual(self.fake.translate_calls, [])
        last = self.fake.chat_calls[0]["messages"][-1]["content"]
        self.assertIn("Translate from Luganda to English: Oli otya?", last)

    def test_invalid_requests_return_400(self):
        cases = [
            ("/chat", {"mode": "general"}),
            ("/chat", {"message": "   "}),
            ("/chat", {"message": "Hi", "mode": "unknown"}),
            ("/chat", {"message": "Hi", "mode": 3}),
            ("/chat", {"message": "Hi", "history": [{"role": "system", "content": "x"}]}),
            ("/chat", {"message": "Hi", "history": [{"role": "user", "content": ""}]}),
            ("/translate", {}),
            ("/translate", {"text": "Hi", "source_language": "fra"}),
            ("/translate", {"text": "Hi", "source_language": "eng", "target_language": "eng"}),
        ]
        for path, body in cases:
            with self.subTest(path=path, body=body):
                status, payload = self.request("POST", path, body)
                self.assertEqual(status, 400)
                self.assertEqual(payload["error"], "invalid_request")
        self.assertEqual(self.fake.chat_calls, [])
        self.assertEqual(self.fake.translate_calls, [])

    def test_malformed_json_and_non_object_body_return_400(self):
        status, payload = self.request("POST", "/chat", raw=b"{not json")
        self.assertEqual((status, payload["error"]), (400, "invalid_request"))
        status, payload = self.request("POST", "/chat", raw=b"[1, 2]")
        self.assertEqual((status, payload["error"]), (400, "invalid_request"))

    def test_unknown_route_and_wrong_method(self):
        status, payload = self.request("GET", "/nope")
        self.assertEqual((status, payload["error"]), (404, "not_found"))
        status, payload = self.request("GET", "/chat")
        self.assertEqual((status, payload["error"]), (405, "method_not_allowed"))

    def test_upstream_error_maps_to_502_without_leaking_detail(self):
        self.fake.error = ApiError(503, "upstream detail with SECRET")
        status, payload = self.request("POST", "/chat", {"message": "Hi"})
        self.assertEqual(status, 502)
        self.assertEqual(payload["error"], "upstream_error")
        self.assertNotIn("SECRET", json.dumps(payload))
        self.assertNotIn("Traceback", json.dumps(payload))

    def test_budget_cap_maps_to_429(self):
        self.fake.error = BudgetGuardError("cap reached")
        status, payload = self.request("POST", "/translate", {"text": "Hi"})
        self.assertEqual(status, 429)
        self.assertEqual(payload["error"], "rate_limited")

    def test_index_serves_mobile_ui(self):
        for path in ("/", "/index.html"):
            with self.subTest(path=path):
                status, payload, content_type = self.request(
                    "GET", path, parse_json=False
                )
                self.assertEqual(status, 200)
                self.assertEqual(content_type, "text/html")
                html = payload.decode("utf-8")
                self.assertIn("Emboozi", html)
                self.assertIn("Okuvvunula", html)
                self.assertIn("Obuyambi", html)
                self.assertIn("Wuliriza (Listen)", html)
                self.assertIn("MediaRecorder", html)
                self.assertNotIn("https://cdn", html)

    def test_transcribe_raw_audio_uses_headers(self):
        status, payload = self.request(
            "POST",
            "/transcribe",
            raw=b"fake-webm",
            headers={
                "Content-Type": "audio/webm",
                "X-Filename": "voice.webm",
                "X-Language": "lug",
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload, {"text": "Oli otya", "language": "lug"})
        call = self.fake.transcribe_calls[0]
        self.assertEqual(call["audio"], b"fake-webm")
        self.assertEqual(call["kwargs"]["filename"], "voice.webm")
        self.assertEqual(call["kwargs"]["content_type"], "audio/webm")
        self.assertEqual(call["kwargs"]["language"], "lug")

    def test_transcribe_multipart_audio_and_language(self):
        boundary = "TESTBOUNDARY"
        body = (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="language"\r\n\r\n'
            "lug\r\n"
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="audio"; filename="note.webm"\r\n'
            "Content-Type: audio/webm\r\n\r\n"
        ).encode("utf-8") + b"voice-bytes" + f"\r\n--{boundary}--\r\n".encode("utf-8")
        status, payload = self.request(
            "POST",
            "/transcribe",
            raw=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["text"], "Oli otya")
        call = self.fake.transcribe_calls[0]
        self.assertEqual(call["audio"], b"voice-bytes")
        self.assertEqual(call["kwargs"]["filename"], "note.webm")
        self.assertEqual(call["kwargs"]["language"], "lug")

    def test_transcribe_rejects_empty_audio(self):
        status, payload = self.request(
            "POST", "/transcribe", raw=b"", headers={"Content-Type": "audio/webm"}
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"], "invalid_request")
        self.assertEqual(self.fake.transcribe_calls, [])

    def test_synthesize_returns_audio_bytes_and_type(self):
        status, payload, content_type = self.request(
            "POST", "/synthesize", {"text": "Oli otya?", "language": "lug"}, parse_json=False
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload, b"FAKEAUDIO")
        self.assertEqual(content_type, "audio/mpeg")
        call = self.fake.synthesize_calls[0]
        self.assertEqual(call["text"], "Oli otya?")
        self.assertEqual(call["kwargs"]["voice"], "Namuli")
        self.assertEqual(call["kwargs"]["language"], "lug")

    def test_synthesize_validation_and_upstream_error(self):
        status, payload = self.request("POST", "/synthesize", {"text": " "})
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"], "invalid_request")
        self.fake.error = ApiError(503, "speech SECRET")
        status, payload = self.request("POST", "/synthesize", {"text": "Oli otya"})
        self.assertEqual(status, 502)
        self.assertEqual(payload["error"], "upstream_error")
        self.assertNotIn("SECRET", json.dumps(payload))

    def test_chat_explainer_domains_add_safety_notes(self):
        expectations = {
            "agriculture": "agricultural extension officer",
            "health": "not medical advice",
            "legal": "not legal advice",
        }
        for domain, needle in expectations.items():
            with self.subTest(domain=domain):
                self.fake.chat_calls.clear()
                status, payload = self.request(
                    "POST",
                    "/chat",
                    {
                        "message": "Nnyamba ku nsonga eno.",
                        "mode": "explainer",
                        "domain": domain,
                    },
                )
                self.assertEqual(status, 200)
                self.assertEqual(payload["domain"], domain)
                self.assertEqual(
                    self.fake.chat_calls[0]["kwargs"]["purpose"], "inference:explainer"
                )
                self.assertIn(needle, self.fake.chat_calls[0]["messages"][0]["content"])

    def test_chat_domain_validation(self):
        cases = [
            {"message": "Hi", "mode": "general", "domain": "health"},
            {"message": "Hi", "mode": "explainer", "domain": "finance"},
            {"message": "Hi", "mode": "explainer", "domain": 2},
        ]
        for body in cases:
            with self.subTest(body=body):
                status, payload = self.request("POST", "/chat", body)
                self.assertEqual(status, 400)
                self.assertEqual(payload["error"], "invalid_request")
        self.assertEqual(self.fake.chat_calls, [])

    def test_explainer_context_valid_domains(self):
        for domain, needle in (
            ("agriculture", "extension officer"),
            ("health", "qualified clinician"),
            ("legal", "qualified advocate"),
        ):
            with self.subTest(domain=domain):
                status, payload = self.request(
                    "GET", f"/explainer-context?domain={domain}"
                )
                self.assertEqual(status, 200)
                self.assertEqual(payload["domain"], domain)
                self.assertIn(needle, payload["context"])
                self.assertIn("DRAFT starter note", payload["context"])

    def test_explainer_context_invalid_domain_returns_400(self):
        for path in (
            "/explainer-context",
            "/explainer-context?domain=",
            "/explainer-context?domain=finance",
            "/explainer-context?domain=..%2Fhealth",
        ):
            with self.subTest(path=path):
                status, payload = self.request("GET", path)
                self.assertEqual(status, 400)
                self.assertEqual(payload["error"], "invalid_request")
        self.assertEqual(self.fake.chat_calls, [])

    def test_explainer_context_missing_file_returns_404(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = InferenceService(self.fake)
            with self.assertRaises(FileNotFoundError):
                service.explainer_context(
                    "health", explainers_dir=Path(tmp)
                )
        missing_server = create_server(
            "127.0.0.1",
            0,
            InferenceService(self.fake),
        )
        # Temporarily point the bound handler at an empty directory.
        bound_service = missing_server.RequestHandlerClass.service  # type: ignore[attr-defined]
        original = bound_service.explainer_context

        def missing(domain, *, explainers_dir=None):
            raise FileNotFoundError(domain)

        bound_service.explainer_context = missing  # type: ignore[method-assign]
        thread = threading.Thread(target=missing_server.serve_forever, daemon=True)
        thread.start()
        try:
            url = f"http://127.0.0.1:{missing_server.server_address[1]}/explainer-context?domain=health"
            with self.assertRaises(urllib.error.HTTPError) as caught:
                urllib.request.urlopen(url, timeout=5)
            self.assertEqual(caught.exception.code, 404)
            payload = json.loads(caught.exception.read().decode("utf-8"))
            self.assertEqual(payload["error"], "not_found")
        finally:
            bound_service.explainer_context = original  # type: ignore[method-assign]
            missing_server.shutdown()
            missing_server.server_close()
            thread.join(timeout=5)

    def test_index_mentions_load_starter_guide(self):
        status, payload, _ = self.request("GET", "/", parse_json=False)
        self.assertEqual(status, 200)
        self.assertIn("Load Starter Guide", payload.decode("utf-8"))

    def test_main_uses_host_env_var_with_safe_default(self):
        # HOST overrides the default bind host; unset or blank HOST keeps
        # the safe 127.0.0.1 default. main() is run with create_server
        # mocked so no real socket is bound.
        import os
        from unittest import mock

        fake_server = SimpleNamespace(
            server_address=("0.0.0.0", 8000),
            serve_forever=lambda: None,
            server_close=lambda: None,
        )

        def run_main(env):
            with (
                mock.patch.dict(os.environ, env, clear=True),
                mock.patch("inference.server.load_dotenv", return_value=None),
                mock.patch(
                    "inference.server.create_server", return_value=fake_server
                ) as mock_create,
                mock.patch("builtins.print") as mock_print,
            ):
                main()
            printed = "\n".join(
                str(call.args[0]) for call in mock_print.call_args_list if call.args
            )
            return mock_create, printed

        mock_create, printed = run_main({"HOST": "0.0.0.0"})
        self.assertEqual(mock_create.call_args.kwargs.get("host"), "0.0.0.0")
        self.assertIn(
            "LugandaGPT inference facade listening on http://0.0.0.0:8000", printed
        )

        for env in ({}, {"HOST": "  "}):
            with self.subTest(env=env):
                mock_create, _ = run_main(env)
                self.assertEqual(
                    mock_create.call_args.kwargs.get("host"), "127.0.0.1"
                )

    def test_service_validation_raises_before_client_call(self):
        service = InferenceService(self.fake)
        with self.assertRaises(ValidationError):
            service.chat({"message": ""})
        with self.assertRaises(ValidationError):
            service.translate(
                {"text": "Hi", "source_language": "lug", "target_language": "lug"}
            )
        self.assertEqual(self.fake.chat_calls, [])
        self.assertEqual(self.fake.translate_calls, [])


if __name__ == "__main__":
    unittest.main()
