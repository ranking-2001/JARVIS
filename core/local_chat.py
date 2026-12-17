"""Local-only conversational engine for the Shadelight HUD.
Adaptation for personal non-commercial use; upstream credits in NOTICE.md.
No tool execution, cloud API, persistent chat history or remote endpoint.
"""
import json
import urllib.request
import urllib.error
import threading

SYSTEM = ("Eres JARVIS, un asistente en español. Trata al usuario como señor "
          "con naturalidad. Responde con claridad. Si no sabes algo, dilo. "
          "No inventes noticias, fuentes ni acciones realizadas. "
          "No tienes acceso a archivos, cámara, navegador ni control del sistema "
          "en esta versión local; no afirmes lo contrario.")

class LocalChat:
    def __init__(self, model="qwen3.5:2b", request=None):
        self.model = model
        self.history = []
        self._lock = threading.Lock()
        self._request = request or self._http

    @staticmethod
    def _http(payload):
        req = urllib.request.Request(
            "http://127.0.0.1:11434/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"})
        # Ignore system proxies and refuse redirects away from loopback.
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *args, **kwargs):
                return None
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), NoRedirect())
        try:
            with opener.open(req, timeout=120) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                raise RuntimeError("Modelo no encontrado. Selecciona un modelo instalado en Ollama.") from exc
            raise RuntimeError("Ollama devolvió un error HTTP: " + str(exc.code)) from exc
        except (OSError, urllib.error.URLError) as exc:
            raise RuntimeError("No se pudo conectar a Ollama en este ordenador. Comprueba que esté abierto.") from exc

    def ask(self, text):
        text = text.strip()
        if not text:
            return ""
        if len(text) > 8000:
            raise ValueError("El mensaje supera el límite local de 8000 caracteres.")
        with self._lock:
            user = {"role": "user", "content": text}
            result = self._request({
                "model": self.model,
                "messages": [{"role": "system", "content": SYSTEM}] + self.history[-8:] + [user],
                "stream": False,
                "options": {"num_ctx": 4096},
                "keep_alive": "2m",
            })
            answer = result.get("message", {}).get("content", "").strip()
            if not answer:
                raise RuntimeError("El modelo devolvió una respuesta vacía.")
            self.history = (self.history + [user, {"role": "assistant", "content": answer}])[-8:]
            return answer

    def reset(self):
        with self._lock:
            self.history.clear()
