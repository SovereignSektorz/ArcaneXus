#!/usr/bin/env python3
import http.server
import json
import os
import socketserver
import sys
import urllib.request

HOST = os.environ.get("LOCAL_GATEWAY_HOST", "127.0.0.1")
PORT = int(os.environ.get("LOCAL_GATEWAY_PORT", "11435"))
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
DEFAULT_MODEL = os.environ.get("LOCAL_DEFAULT_MODEL", "morningstar")
GEMINI_ALIAS = os.environ.get("LOCAL_GEMINI_MODEL", DEFAULT_MODEL)
MUSE_ALIAS = os.environ.get("LOCAL_MUSE_MODEL", DEFAULT_MODEL)


def resolve_model(name: str) -> str:
    n = (name or "").lower()
    if "gemini" in n:
        return GEMINI_ALIAS
    if "muse" in n:
        return MUSE_ALIAS
    return name or DEFAULT_MODEL


def ollama_post(path: str, payload: dict) -> dict:
    p = dict(payload)
    p.setdefault("keep_alive", "10m")
    if path == "/api/chat":
        p["stream"] = True
        req = urllib.request.Request(
            f"{OLLAMA_URL}{path}",
            data=json.dumps(p).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        chunks = []
        last = {}
        with urllib.request.urlopen(req, timeout=300) as resp:
            for raw in resp:
                line = raw.decode("utf-8").strip()
                if not line:
                    continue
                obj = json.loads(line)
                last = obj
                c = obj.get("message", {}).get("content", "")
                if c:
                    chunks.append(c)
        last.setdefault("message", {})["content"] = "".join(chunks)
        return last
    req = urllib.request.Request(
        f"{OLLAMA_URL}{path}",
        data=json.dumps(p).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        return json.loads(resp.read().decode("utf-8"))


def ollama_get(path: str) -> dict:
    with urllib.request.urlopen(f"{OLLAMA_URL}{path}", timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


class GatewayHandler(http.server.BaseHTTPRequestHandler):
    def _send_json(self, code: int, obj: dict):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(raw.decode("utf-8"))

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/generate_204", "/gen_204"):
            self.send_response(204)
            self.end_headers()
            return
        if path in ("/hotspot-detect.html", "/library/test/success.html"):
            body = b"<HTML><HEAD><TITLE>Success</TITLE></HEAD><BODY>Success</BODY></HTML>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path in ("/ncsi.txt", "/connecttest.txt"):
            body = b"Microsoft Connect Test"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/health":
            self._send_json(200, {"status": "online", "ollama": OLLAMA_URL, "default_model": DEFAULT_MODEL})
            return
        if path == "/v1/models":
            tags = ollama_get("/api/tags").get("models", [])
            data = [{"id": m["name"], "object": "model"} for m in tags]
            data.extend([
                {"id": "gemini-2.5-flash", "object": "model"},
                {"id": "gemini-2.5-pro", "object": "model"},
                {"id": "muse-local", "object": "model"},
            ])
            self._send_json(200, {"object": "list", "data": data})
            return
        if path == "/v1beta/models":
            self._send_json(200, {
                "models": [
                    {"name": "models/gemini-2.5-flash", "displayName": f"Local ({GEMINI_ALIAS})"},
                    {"name": "models/gemini-2.5-pro", "displayName": f"Local ({GEMINI_ALIAS})"},
                ]
            })
            return
        self._send_json(404, {"error": f"unhandled GET {path}"})

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        try:
            body = self._read_json()
        except Exception as exc:
            self._send_json(400, {"error": f"invalid json: {exc}"})
            return

        if path == "/v1/chat/completions":
            model = resolve_model(body.get("model", DEFAULT_MODEL))
            res = ollama_post("/api/chat", {
                "model": model,
                "messages": body.get("messages", []),
                "stream": False,
            })
            text = res.get("message", {}).get("content", "")
            self._send_json(200, {
                "id": "local-chatcmpl",
                "object": "chat.completion",
                "model": model,
                "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
            })
            return

        if path.startswith("/v1beta/models/") and (":generateContent" in path or ":streamGenerateContent" in path):
            req_model = path.split("/v1beta/models/", 1)[1].split(":", 1)[0]
            model = resolve_model(req_model)
            messages = []
            sys_inst = body.get("systemInstruction", {})
            sys_parts = sys_inst.get("parts", []) if isinstance(sys_inst, dict) else []
            if sys_parts:
                messages.append({"role": "system", "content": "\n".join(p.get("text", "") for p in sys_parts if "text" in p)})
            for item in body.get("contents", []):
                role = "assistant" if item.get("role") == "model" else "user"
                text = "\n".join(p.get("text", "") for p in item.get("parts", []) if "text" in p)
                messages.append({"role": role, "content": text})
            res = ollama_post("/api/chat", {"model": model, "messages": messages, "stream": False})
            text = res.get("message", {}).get("content", "")
            self._send_json(200, {
                "candidates": [{
                    "content": {"role": "model", "parts": [{"text": text}]},
                    "finishReason": "STOP",
                    "index": 0,
                }],
                "modelVersion": model,
            })
            return

        self._send_json(404, {"error": f"unhandled POST {path}"})

    def log_message(self, fmt, *args):
        sys.stderr.write(f"[local-ai-gateway] {fmt % args}\n")


class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


if __name__ == "__main__":
    print(f"Listening on http://{HOST}:{PORT} -> {OLLAMA_URL} (default={DEFAULT_MODEL})", flush=True)
    ThreadingHTTPServer((HOST, PORT), GatewayHandler).serve_forever()
