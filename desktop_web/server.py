"""Private desktop UI for the local JARVIS engine."""
import json
import os
import subprocess
import calls
import sys
import threading
import webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from core.local_chat import LocalChat, installed_models

engine_lock = threading.Lock()
HOST = "127.0.0.1:8765"


def launch_phone_link():
    """Only launch the local Windows package. Never pass user data to the shell."""
    if sys.platform != "win32":
        raise RuntimeError("Enlace Móvil requiere Windows. Usa el marcador del sistema.")
    base = Path(os.environ["SystemRoot"])
    ps = base / "System32/WindowsPowerShell/v1.0/powershell.exe"
    script = (
        "$ErrorActionPreference='Stop';"
        "$pkg=Get-AppxPackage -Name Microsoft.YourPhone | Select-Object -First 1;"
        "if (!$pkg) {exit 2};"
        "$app=(Get-AppxPackageManifest -Package $pkg.PackageFullName).Package.Applications.Application | "
        "Sort-Object { $_.Id -ne 'App' } | Select-Object -First 1;"
        "if (!$app) {exit 3};"
        "Start-Process -FilePath ($env:SystemRoot+'\\explorer.exe') "
        "-ArgumentList ('shell:AppsFolder\\'+$pkg.PackageFamilyName+'!'+$app.Id)"
    )
    try:
        subprocess.run([str(ps), "-NoProfile", "-NonInteractive", "-Command", script],
                       check=True, timeout=12, capture_output=True, creationflags=0x08000000)
    except (OSError,subprocess.SubprocessError) as exc:
        raise RuntimeError("Abre Enlace Móvil desde Inicio y selecciona Llamadas.") from exc


def models():
    return [name for name in installed_models() if "cloud" not in name.lower()]


def ask(data):
    model = data.get("model")
    prompt = data.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 8000:
        raise ValueError("Escribe entre 1 y 8000 caracteres.")
    if not model or model not in models():
        raise ValueError("Elige un modelo local instalado en Ajustes.")
    history = data.get("history", [])
    memory = data.get("memory", "")
    if not isinstance(history, list) or not isinstance(memory, str):
        raise ValueError("Contexto inválido.")
    if not engine_lock.acquire(False):
        raise RuntimeError("Ya hay una consulta en curso. Espera a que termine.")
    try:
        engine = LocalChat(model)
        engine.light = data.get("light") is True
        engine.restore_history(history[-8:])
        return {"answer": engine.ask(prompt, context=memory)}
    finally:
        engine_lock.release()


class Handler(BaseHTTPRequestHandler):
    def send(self, code, value, mime="application/json"):
        body = value if isinstance(value, bytes) else json.dumps(value).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'none'")
        self.send_header("Permissions-Policy", "microphone=(self), camera=(), geolocation=()")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") != HOST:
            return self.send(403, {})
        files = {"/incoming.js":("incoming.js","text/javascript"),"/phone.js": ("phone.js", "text/javascript"), "/calls.js": ("calls.js", "text/javascript"), "/": ("index.html", "text/html"), "/ui.css": ("ui.css","text/css"),
                 "/app.js": ("app.js","text/javascript")}
        if self.path in files:
            name, mime = files[self.path]
            return self.send(200, (ROOT / name).read_bytes(), mime)
        if self.path == "/models":
            try:
                return self.send(200, {"models": models()})
            except (RuntimeError, ValueError, OSError):
                return self.send(503, {"error":"Abre Ollama en el PC y pulsa Actualizar modelos en Ajustes."})
        return self.send(404, {})

    def do_POST(self):
        if self.path == "/signal" and self.headers.get("Host")==HOST:
            return calls.handle(self,True)
        if (self.path not in ("/chat", "/phone-link") or self.headers.get("Host") != HOST or
            self.headers.get("Origin") != "http://" + HOST or
            self.headers.get_content_type() != "application/json"):
            return self.send(403, {})
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n <= 1200000:
                return self.send(413, {"error":"Petición demasiado grande."})
            data = json.loads(self.rfile.read(n))
            if not isinstance(data, dict):
                raise ValueError("Petición inválida.")
            if self.path == "/phone-link":
                if data != {"open": True} or self.headers.get("X-Jarvis-Desktop") != "phone":
                    return self.send(403, {})
                launch_phone_link()
                result = {"requested": True}
            else:
                result = ask(data)
        except (ValueError, RuntimeError) as err:
            return self.send(400, {"error":str(err)[:300]})
        except Exception:
            return self.send(503, {"error":"Error del motor local. Comprueba Ollama y la memoria disponible."})
        self.send(200, result)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1",8765),Handler) as server:
        calls.start(Handler,ROOT)
        print("JARVIS  http://" + HOST + "   |   Ctrl+C para cerrar", flush=True)
        if "--no-browser" not in sys.argv:
            webbrowser.open("http://" + HOST)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
