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

def installed_models():
    """List installed Ollama models. Never download or select a cloud model."""
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        with opener.open("http://127.0.0.1:11434/api/tags", timeout=5) as response:
            result = json.load(response)
    except (OSError, urllib.error.URLError) as exc:
        raise RuntimeError("Ollama no responde en este equipo.") from exc
    return [m["name"] for m in result.get("models", [])
            if isinstance(m.get("name"), str)
            and not m["name"].endswith("-cloud") and ":cloud" not in m["name"]]

class VoiceGate:
    """Frame-based end-of-speech detector, independent of the audio backend."""
    def __init__(self, threshold=0.012, silence_frames=18, start_frames=3,
                 max_frames=750, wait_frames=250):
        self.threshold = threshold
        self.silence_frames = silence_frames
        self.start_frames = start_frames
        self.max_frames = max_frames
        self.wait_frames = wait_frames
        self.frames = 0
        self.loud = 0
        self.quiet = 0
        self.started = False

    def feed(self, rms):
        self.frames += 1
        if not self.started:
            self.loud = self.loud + 1 if rms >= self.threshold else 0
            if self.loud >= self.start_frames:
                self.started = True
                self.frames = 0
                return "start"
            return "timeout" if self.frames >= self.wait_frames else "waiting"
        self.quiet = self.quiet + 1 if rms < self.threshold else 0
        if self.quiet >= self.silence_frames or self.frames >= self.max_frames:
            return "end"
        return "speech"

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
        if self.model.endswith("-cloud") or ":cloud" in self.model:
            raise ValueError("Selecciona un modelo local, no uno de la nube.")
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
