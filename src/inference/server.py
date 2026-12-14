"""Localhost HTTP facade over the Sunbird chat client.

Standard library only. Binds to 127.0.0.1 by default (set ``HOST`` to
override) and delegates to ``SunbirdClient`` (hosted Sunflower), so no
local model is loaded and no GPU is required. This is a private
development facade, not a public API: there is no authentication,
streaming, or rate limiting beyond the client's own request cap. Do
not bind it to a public interface.

Run with ``python -m inference.server`` (host from ``HOST``, default
127.0.0.1; port from ``PORT``, default 8000).
"""

from __future__ import annotations

import json
import os
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Protocol

from sunbird_api import (
    ApiError,
    AuthError,
    BudgetGuardError,
    ConfigError,
    SunbirdClient,
    SunbirdError,
)

def load_dotenv(env_file: str | Path | None = None) -> Path | None:
    """Load KEY=VALUE pairs from a .env file into os.environ (no overrides).

    Searches the given file, else the current directory upward to the repo
    root (the folder containing this package's parent). Keys are also
    stored under their upper-case form so a mixed-case key in .env such as
    ``sunbird_API_TOKEN`` satisfies the client's ``SUNBIRD_API_TOKEN``
    lookup. Existing environment variables always win. Returns the path
    loaded, or None. Values are never logged.
    """
    if env_file is not None:
        candidates = [Path(env_file)]
    else:
        candidates = []
        seen: set[Path] = set()
        starts = [Path.cwd(), *Path.cwd().parents, Path(__file__).resolve().parents[2]]
        for start in starts:
            candidate = start / ".env"
            if candidate not in seen:
                seen.add(candidate)
                candidates.append(candidate)
    for path in candidates:
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            key, _, value = stripped.partition("=")
            key = key.strip()
            if key.lower().startswith("export "):
                key = key[7:].strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            if not key:
                continue
            for name in (key, key.upper()):
                if name not in os.environ:
                    os.environ[name] = value
        return path
    return None


load_dotenv()

HOST = "127.0.0.1"
DEFAULT_PORT = 8000
MAX_BODY_BYTES = 256 * 1024
MAX_AUDIO_BYTES = 10 * 1024 * 1024
MAX_MESSAGE_CHARS = 4000
MAX_CONTEXT_CHARS = 8000
MAX_HISTORY_ITEMS = 20
STATIC_INDEX = Path(__file__).resolve().parent / "static" / "index.html"
EXPLAINERS_DIR = Path(__file__).resolve().parents[2] / "data" / "explainers"

MODES = ("general", "translate_draft", "explainer")
EXPLAINER_DOMAINS = ("agriculture", "health", "legal")
_LANGUAGE_ALIASES = {"en": "eng", "eng": "eng", "lg": "lug", "lug": "lug"}
_ROLES_WITHOUT_SYSTEM = ("user", "assistant")

_BASE_INSTRUCTION = (
    "You are LugandaGPT, a helpful assistant for Luganda speakers. "
    "Respond in Luganda unless the user explicitly asks for another language. "
    "Be accurate and concise. If you do not know something, or a specific fact, "
    "book, person, place or number is uncertain, say so plainly in Luganda "
    "(for example: 'Simanyi.') and do not invent details."
)
_MODE_INSTRUCTIONS = {
    "general": "Answer the user's request directly and helpfully.",
    "translate_draft": (
        "Help with translation and drafting. Preserve names, dates and numbers "
        "exactly as given. Do not add facts that are not in the source text; "
        "if the meaning is unclear, say so and give the most faithful rendering."
    ),
    "explainer": (
        "Explain the topic in simple, clear Luganda for a general reader."
    ),
}
_DOMAIN_NOTES = {
    "agriculture": (
        "Domain: agriculture. Give clear, practical Luganda guidance (for example "
        "soil preparation, planting time, pests and diseases, and safe handling of "
        "inputs). The answer is general information only: for a specific farm "
        "decision, advise the user to consult a local agricultural extension "
        "officer or experienced farmer, especially before applying chemicals or "
        "spending significant money."
    ),
    "health": (
        "Domain: health. Give clear, practical Luganda guidance in general terms. "
        "This is general information, not medical advice: for symptoms, diagnosis, "
        "treatment or medicine decisions, advise the user to consult a qualified "
        "clinician or nearby health facility promptly. Do not diagnose."
    ),
    "legal": (
        "Domain: legal. Give clear, practical Luganda guidance in general terms. "
        "This is general information, not legal advice: for a specific case, "
        "deadlines, or documents, advise the user to consult a qualified advocate "
        "or the relevant local authority. Do not present court outcomes as certain."
    ),
}


class ValidationError(ValueError):
    """Request payload failed validation; message is safe to return."""


class ChatBackend(Protocol):
    """Structural type for the client the service delegates to."""

    def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> Any: ...

    def translate(self, text: str, **kwargs: Any) -> Any: ...

    def transcribe_audio(self, audio_bytes: bytes, **kwargs: Any) -> str: ...

    def synthesize_speech(self, text: str, **kwargs: Any) -> tuple[bytes, str]: ...


def _system_prompt(mode: str, context: str, domain: str = "") -> str:
    text = _BASE_INSTRUCTION + "\n" + _MODE_INSTRUCTIONS[mode]
    if mode == "explainer" and domain:
        text += "\n" + _DOMAIN_NOTES[domain]
    if mode == "explainer":
        if context:
            text += (
                "\nUse only the verified reference text below as your factual "
                "source. If the answer is not in it, say that the reference "
                "does not cover it instead of guessing."
                f"\nVerified reference:\n{context}"
            )
        else:
            text += (
                "\nNo verified reference was supplied. Do not invent specific "
                "facts; if unsure, say so plainly."
            )
    return text


def _required_string(body: dict[str, Any], field: str, *, max_chars: int) -> str:
    value = body.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"'{field}' must be a non-empty string")
    if len(value) > max_chars:
        raise ValidationError(f"'{field}' exceeds {max_chars} characters")
    return value


def _optional_string(
    body: dict[str, Any], field: str, *, max_chars: int, default: str = ""
) -> str:
    value = body.get(field, default)
    if not isinstance(value, str):
        raise ValidationError(f"'{field}' must be a string")
    if len(value) > max_chars:
        raise ValidationError(f"'{field}' exceeds {max_chars} characters")
    return value


def _validated_history(body: dict[str, Any]) -> list[dict[str, str]]:
    raw = body.get("history", [])
    if raw is None:
        return []
    if not isinstance(raw, list) or len(raw) > MAX_HISTORY_ITEMS:
        raise ValidationError(
            f"'history' must be a list of at most {MAX_HISTORY_ITEMS} items"
        )
    history: list[dict[str, str]] = []
    for item in raw:
        if not isinstance(item, dict):
            raise ValidationError("each 'history' item must be an object")
        role = item.get("role")
        if role not in _ROLES_WITHOUT_SYSTEM:
            raise ValidationError("'history' roles must be 'user' or 'assistant'")
        content = item.get("content")
        if not isinstance(content, str) or not content.strip():
            raise ValidationError("'history' content must be a non-empty string")
        if len(content) > MAX_MESSAGE_CHARS:
            raise ValidationError(
                f"'history' content exceeds {MAX_MESSAGE_CHARS} characters"
            )
        history.append({"role": role, "content": content})
    return history


def _language_code(value: Any, field: str) -> str:
    if not isinstance(value, str):
        raise ValidationError(f"'{field}' must be a string")
    code = _LANGUAGE_ALIASES.get(value.strip().lower())
    if code is None:
        raise ValidationError(f"unsupported '{field}': {value!r} (use 'eng' or 'lug')")
    return code


class InferenceService:
    """Transport-independent request handling, so tests need no socket."""

    def __init__(self, client: ChatBackend | None = None) -> None:
        self._client: ChatBackend = client if client is not None else SunbirdClient()

    def health(self) -> dict[str, Any]:
        configured = bool(
            os.environ.get("SUNBIRD_API_TOKEN")
            or os.environ.get("sunbird_API_TOKEN")
            or (os.environ.get("SUNBIRD_USERNAME") and os.environ.get("SUNBIRD_PASSWORD"))
        )
        return {
            "status": "ok",
            "backend": "sunbird",
            "credentials_configured": configured,
        }

    def explainer_context(
        self, domain: Any, *, explainers_dir: Path = EXPLAINERS_DIR
    ) -> dict[str, Any]:
        if not isinstance(domain, str) or domain not in EXPLAINER_DOMAINS:
            raise ValidationError(
                "unsupported 'domain' "
                f"(use one of {', '.join(EXPLAINER_DOMAINS)})"
            )
        path = explainers_dir / f"{domain}.md"
        try:
            context = path.read_text(encoding="utf-8")
        except OSError:
            raise FileNotFoundError(domain) from None
        return {"domain": domain, "context": context}

    def chat(self, body: Any) -> dict[str, Any]:
        if not isinstance(body, dict):
            raise ValidationError("request body must be a JSON object")
        message = _required_string(body, "message", max_chars=MAX_MESSAGE_CHARS)
        mode = _optional_string(body, "mode", max_chars=32, default="general")
        if mode not in MODES:
            raise ValidationError(
                f"unsupported 'mode': {mode!r} (use one of {', '.join(MODES)})"
            )
        context = _optional_string(body, "context", max_chars=MAX_CONTEXT_CHARS)
        domain = _optional_string(body, "domain", max_chars=32)
        if domain:
            if mode != "explainer":
                raise ValidationError("'domain' is only supported when mode is 'explainer'")
            if domain not in EXPLAINER_DOMAINS:
                raise ValidationError(
                    "unsupported 'domain': "
                    f"{domain!r} (use one of {', '.join(EXPLAINER_DOMAINS)})"
                )
        messages: list[dict[str, str]] = [
            {"role": "system", "content": _system_prompt(mode, context, domain)}
        ]
        messages.extend(_validated_history(body))
        messages.append({"role": "user", "content": message})
        result = self._client.chat(messages, purpose=f"inference:{mode}")
        return {
            "reply": result.text,
            "mode": mode,
            "domain": domain or None,
            "model": result.model,
            "finish_reason": result.finish_reason,
        }

    def translate(self, body: Any) -> dict[str, Any]:
        if not isinstance(body, dict):
            raise ValidationError("request body must be a JSON object")
        text = _required_string(body, "text", max_chars=MAX_MESSAGE_CHARS)
        source = _language_code(body.get("source_language", "eng"), "source_language")
        target = _language_code(body.get("target_language", "lug"), "target_language")
        if source == target:
            raise ValidationError("'source_language' and 'target_language' must differ")
        if source == "eng" and target == "lug":
            # SunbirdClient.translate() is English-to-Luganda only.
            result = self._client.translate(text, purpose="inference:translate")
        else:
            result = self._client.chat(
                [
                    {
                        "role": "system",
                        "content": (
                            "Translate faithfully. Preserve names, dates and "
                            "numbers exactly. Add nothing that is not in the "
                            "source text."
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"Translate from Luganda to English: {text.strip()}",
                    },
                ],
                purpose="inference:translate",
            )
        return {
            "translation": result.text,
            "source_language": source,
            "target_language": target,
            "model": result.model,
        }

    def transcribe(
        self,
        audio_bytes: bytes,
        *,
        filename: str = "voice.webm",
        content_type: str = "audio/webm",
        language: str = "lug",
    ) -> dict[str, Any]:
        if not isinstance(audio_bytes, (bytes, bytearray)) or not audio_bytes:
            raise ValidationError("audio payload must be non-empty")
        if len(audio_bytes) > MAX_AUDIO_BYTES:
            raise ValidationError(f"audio payload must be at most {MAX_AUDIO_BYTES} bytes")
        language_code = _language_code(language, "language")
        text = self._client.transcribe_audio(
            bytes(audio_bytes),
            filename=filename or "voice.webm",
            content_type=content_type or "audio/webm",
            language=language_code,
            purpose="inference:transcribe",
        )
        return {"text": text, "language": language_code}

    def synthesize(self, body: Any) -> tuple[bytes, str]:
        if not isinstance(body, dict):
            raise ValidationError("request body must be a JSON object")
        text = _required_string(body, "text", max_chars=MAX_MESSAGE_CHARS)
        language = _language_code(body.get("language", "lug"), "language")
        voice = _optional_string(body, "voice", max_chars=64, default="Namuli")
        if not voice.strip():
            raise ValidationError("'voice' must be a non-empty string")
        audio, content_type = self._client.synthesize_speech(
            text,
            language=language,
            voice=voice.strip(),
            purpose="inference:synthesize",
        )
        if not isinstance(audio, (bytes, bytearray)) or not audio:
            raise SunbirdError("upstream model service returned an error")
        return bytes(audio), content_type or "audio/mpeg"


def _parse_multipart_audio(body: bytes, content_type: str) -> tuple[bytes, str, str, str]:
    """Extract (audio, filename, content_type, language) from multipart/form-data."""
    boundary = ""
    for part in content_type.split(";"):
        part = part.strip()
        if part.lower().startswith("boundary="):
            boundary = part.split("=", 1)[1].strip().strip('"')
            break
    if not boundary:
        raise ValidationError("multipart boundary is missing")
    marker = ("--" + boundary).encode("utf-8")
    audio = b""
    filename = "voice.webm"
    part_type = "audio/webm"
    language = "lug"
    for chunk in body.split(marker)[1:]:
        if chunk.startswith(b"--"):
            break
        if chunk.startswith(b"\r\n"):
            chunk = chunk[2:]
        header_blob, separator, data = chunk.partition(b"\r\n\r\n")
        if not separator:
            header_blob, separator, data = chunk.partition(b"\n\n")
            if not separator:
                continue
        headers = header_blob.decode("utf-8", errors="replace").lower()
        if data.endswith(b"\r\n"):
            data = data[:-2]
        if 'name="audio"' in headers:
            audio = data
            for line in headers.splitlines():
                if "filename=" in line:
                    filename = line.split("filename=", 1)[1].strip().strip('"') or filename
                if line.startswith("content-type:"):
                    part_type = line.split(":", 1)[1].strip() or part_type
        elif 'name="language"' in headers:
            language = data.decode("utf-8", errors="replace").strip() or language
    if not audio:
        raise ValidationError("multipart body must include an 'audio' file part")
    return audio, filename, part_type, language


def _error_payload(error: str, message: str) -> dict[str, Any]:
    return {"error": error, "message": message}


def _status_for(exc: Exception) -> tuple[int, str, str]:
    """Map backend failures to a safe status and generic message."""
    if isinstance(exc, BudgetGuardError):
        return 429, "rate_limited", "request limit reached; try again later"
    if isinstance(exc, (AuthError, ConfigError)):
        return 502, "backend_unavailable", "chat backend is not configured"
    if isinstance(exc, ApiError):
        return 502, "upstream_error", "upstream model service returned an error"
    if isinstance(exc, SunbirdError):
        return 502, "upstream_error", "upstream model service returned an error"
    return 500, "internal_error", "internal error"


class InferenceHandler(BaseHTTPRequestHandler):
    """HTTP routing only; all validation and delegation live in the service."""

    service: InferenceService = InferenceService()

    def log_message(self, format: str, *args: Any) -> None:
        pass

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read_body(self, max_bytes: int) -> bytes:
        length_header = self.headers.get("Content-Length")
        try:
            length = int(length_header) if length_header is not None else 0
        except ValueError:
            raise ValidationError("invalid Content-Length")
        if length < 0 or length > max_bytes:
            raise ValidationError(f"request body must be at most {max_bytes} bytes")
        return self.rfile.read(length) if length else b""

    def _read_json(self) -> Any:
        raw = self._read_body(MAX_BODY_BYTES)
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValidationError("request body must be valid JSON")

    def _send_bytes(self, status: int, raw: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_index(self) -> None:
        try:
            raw = STATIC_INDEX.read_bytes()
        except OSError:
            self._send_json(404, _error_payload("not_found", "route not found"))
            return
        self._send_bytes(200, raw, "text/html; charset=utf-8")

    def _transcribe_from_request(self) -> dict[str, Any]:
        content_type = self.headers.get("Content-Type", "")
        if content_type.lower().startswith("multipart/form-data"):
            raw = self._read_body(MAX_AUDIO_BYTES + MAX_BODY_BYTES)
            audio, filename, part_type, language = _parse_multipart_audio(raw, content_type)
            header_language = self.headers.get("X-Language", "").strip()
            if header_language:
                language = header_language
            return self.service.transcribe(
                audio,
                filename=filename,
                content_type=part_type,
                language=language,
            )
        raw = self._read_body(MAX_AUDIO_BYTES)
        return self.service.transcribe(
            raw,
            filename=self.headers.get("X-Filename", "voice.webm") or "voice.webm",
            content_type=content_type or "audio/webm",
            language=self.headers.get("X-Language", "lug") or "lug",
        )

    def _dispatch(self, method: str) -> None:
        try:
            parsed = urllib.parse.urlsplit(self.path)
            path = parsed.path
            if method == "GET" and path in ("/", "/index.html"):
                self._send_index()
                return
            if method == "GET" and path == "/health":
                self._send_json(200, self.service.health())
                return
            if method == "GET" and path == "/explainer-context":
                query = urllib.parse.parse_qs(parsed.query)
                domain_values = query.get("domain", [""])
                domain = domain_values[0] if domain_values else ""
                try:
                    payload = self.service.explainer_context(domain)
                except FileNotFoundError:
                    self._send_json(
                        404,
                        _error_payload("not_found", "explainer context not found"),
                    )
                    return
                self._send_json(200, payload)
                return
            if method == "POST" and path == "/transcribe":
                self._send_json(200, self._transcribe_from_request())
                return
            if method == "POST" and path == "/synthesize":
                audio, content_type = self.service.synthesize(self._read_json())
                self._send_bytes(200, audio, content_type)
                return
            if method == "POST" and path in ("/chat", "/translate"):
                body = self._read_json()
                payload = (
                    self.service.chat(body)
                    if path == "/chat"
                    else self.service.translate(body)
                )
                self._send_json(200, payload)
                return
            if path in ("/", "/index.html", "/health", "/explainer-context", "/chat", "/translate", "/transcribe", "/synthesize"):
                self._send_json(
                    405, _error_payload("method_not_allowed", "method not allowed")
                )
                return
            self._send_json(404, _error_payload("not_found", "route not found"))
        except ValidationError as exc:
            self._send_json(400, _error_payload("invalid_request", str(exc)))
        except (ApiError, AuthError, BudgetGuardError, ConfigError, SunbirdError) as exc:
            status, error, message = _status_for(exc)
            self._send_json(status, _error_payload(error, message))

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")


def create_server(
    host: str = HOST,
    port: int | None = None,
    service: InferenceService | None = None,
) -> ThreadingHTTPServer:
    if port is None:
        port = int(os.environ.get("PORT", str(DEFAULT_PORT)))
    handler = InferenceHandler
    if service is not None:
        handler = type(
            "BoundInferenceHandler", (InferenceHandler,), {"service": service}
        )
    return ThreadingHTTPServer((host, port), handler)


def main() -> None:
    loaded = load_dotenv()
    if loaded is not None:
        print(f"Loaded environment from {loaded}", flush=True)
    else:
        print("No .env file found; using process environment only.", flush=True)
    if not (
        os.environ.get("SUNBIRD_API_TOKEN")
        or os.environ.get("sunbird_API_TOKEN")
        or (os.environ.get("SUNBIRD_USERNAME") and os.environ.get("SUNBIRD_PASSWORD"))
    ):
        print(
            "WARNING: no Sunbird credentials found (SUNBIRD_API_TOKEN). "
            "Chat/translate/voice calls will return 502 until a token is set.",
            flush=True,
        )
    host = os.environ.get("HOST", "127.0.0.1").strip() or "127.0.0.1"
    server = create_server(host=host)
    host, port = server.server_address[0], server.server_address[1]
    print(f"LugandaGPT inference facade listening on http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
