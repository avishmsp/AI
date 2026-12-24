import json
import os
import ssl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).parent
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/static/style.css": ("style.css", "text/css; charset=utf-8"),
    "/static/app.js": ("app.js", "text/javascript; charset=utf-8"),
}
API_URL = "https://generativelanguage.googleapis.com/v1beta/models"
MAX_BODY_BYTES = 64 * 1024
SYSTEM_CA_BUNDLE = "/etc/ssl/cert.pem"
CA_FILE = os.environ.get("SSL_CERT_FILE") or (
    SYSTEM_CA_BUNDLE if os.path.isfile(SYSTEM_CA_BUNDLE) else None
)
SSL_CONTEXT = ssl.create_default_context(cafile=CA_FILE)


class ChatHandler(BaseHTTPRequestHandler):
    def send_json(self, status, body):
        encoded = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self):
        if self.path == "/api/health":
            return self.send_json(200, {"configured": bool(os.environ.get("GEMINI_API_KEY"))})

        file_info = STATIC_FILES.get(self.path)
        if file_info is None:
            self.send_error(404)
            return

        filename, content_type = file_info
        content = (ROOT / "static" / filename).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        if self.path != "/api/chat":
            self.send_error(404)
            return

        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return self.send_json(503, {"error": "Set GEMINI_API_KEY in your environment to use Gemini."})

        try:
            body_size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self.send_json(400, {"error": "Invalid request length."})
        if body_size <= 0 or body_size > MAX_BODY_BYTES:
            return self.send_json(413, {"error": "Request must be between 1 byte and 64 KB."})

        try:
            payload = json.loads(self.rfile.read(body_size))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return self.send_json(400, {"error": "Request body must be valid JSON."})

        messages = payload.get("messages") if isinstance(payload, dict) else None
        if not isinstance(messages, list) or not messages or len(messages) > 40:
            return self.send_json(400, {"error": "Provide between 1 and 40 chat messages."})

        for message in messages:
            if (
                not isinstance(message, dict)
                or message.get("role") not in ("user", "assistant")
                or not isinstance(message.get("content"), str)
                or not message["content"].strip()
                or len(message["content"]) > 12000
            ):
                return self.send_json(400, {"error": "Each message needs a user or assistant role and non-empty text under 12,000 characters."})

        contents = [
            {
                "role": "model" if message["role"] == "assistant" else "user",
                "parts": [{"text": message["content"]}],
            }
            for message in messages
        ]
        model = quote(os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"), safe="")
        request_body = json.dumps(
            {
                "contents": contents,
                "generationConfig": {"maxOutputTokens": 1024},
            }
        ).encode("utf-8")
        request = Request(
            f"{API_URL}/{model}:generateContent",
            data=request_body,
            headers={
                "content-type": "application/json",
                "x-goog-api-key": api_key,
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=60, context=SSL_CONTEXT) as response:
                result = json.loads(response.read())
        except HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            return self.send_json(502, {"error": f"Gemini API returned HTTP {error.code}: {detail}"})
        except (URLError, TimeoutError) as error:
            return self.send_json(502, {"error": f"Could not reach the Gemini API: {error}"})
        except json.JSONDecodeError:
            return self.send_json(502, {"error": "Gemini API returned an invalid response."})

        candidates = result.get("candidates", [])
        text = "\n".join(
            part["text"]
            for candidate in candidates
            for part in candidate.get("content", {}).get("parts", [])
            if isinstance(part.get("text"), str)
        )
        if not text:
            return self.send_json(502, {"error": "Gemini API response did not contain text."})
        self.send_json(200, {"reply": text})


if __name__ == "__main__":
    address = ("127.0.0.1", int(os.environ.get("PORT", "8000")))
    print(f"Gemini Chat is running at http://{address[0]}:{address[1]}")
    ThreadingHTTPServer(address, ChatHandler).serve_forever()
