"""One private pair per desktop. No recording, STUN, TURN or public signaling."""
import io
import os
import re
import secrets
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LOCAL = "http://127.0.0.1:8766"
PUBLIC = os.getenv("JARVIS_CALL_ORIGIN", "").rstrip("/") or LOCAL
if PUBLIC != LOCAL and not re.fullmatch(r"https://[a-zA-Z0-9.-]+(:[0-9]{1,5})?", PUBLIC):
    raise ValueError("JARVIS_CALL_ORIGIN debe ser el origen HTTPS privado, sin ruta.")


def packet(mac):
    raw = bytes.fromhex(mac.replace("-", "").replace(":", ""))
    if len(raw) != 6 or raw[0] & 1 or not any(raw):
        raise ValueError("MAC no válida.")
    return b"\xff"*6 + raw*16


def wake():
    data = packet(os.environ.get("JARVIS_WAKE_MAC", ""))
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.sendto(data, ("255.255.255.255", 9))


def token():
    return secrets.token_urlsafe(32)


class Pair:
    def __init__(self):
        self.lock = threading.Lock()
        self.until = 0
        self.keys = {}
        self.invite = None
        self.last_wake = -60

    def process(self, data, host):
        with self.lock:
            now = time.monotonic()
            op = data.get("op")
            if host and op == "wake":
                if now - self.last_wake < 15:
                    raise ValueError("Espera 15 segundos para repetir.")
                wake()
                self.last_wake = now
                return {"sent": True}
            if host and op == "create":
                if self.until > now and self.keys.get("guest"):
                    raise ValueError("Hay otra sesión abierta. Finalízala primero.")
                self.invite = token()
                self.keys = {"host": token()}
                self.until = now + 180
                self.events = {"host": [], "guest": []}
                self.last_ping = -60
                self.caller = None
                self.connected = False
                self.last = {"host": now, "guest": now}
                return {"key": self.keys["host"], "url": PUBLIC + "/#" + self.invite}
            if now >= self.until:
                raise ValueError("Sesión caducada. Genera otro enlace.")
            role, other = ("host", "guest") if host else ("guest", "host")
            if not host and op == "join" and self.invite and data.get("invite") == self.invite:
                self.invite = None
                self.keys[role] = token()
                self.until = now + 7200
                self.last[role] = now
                self.events[other].append({"type": "ready"})
                return {"key":self.keys[role]}
            if not self.keys.get(role) or data.get("key") != self.keys[role]:
                raise ValueError("Credencial de llamada inválida.")
            self.last[role] = now
            if op == "leave":
                self.until = 0
                return {}
            if op == "poll":
                if "guest" in self.keys and now-self.last[other] > 45:
                    self.until = 0
                    raise ValueError("El otro dispositivo se desconectó.")
                result, self.events[role] = self.events[role], []
                return {"events":result}
            if "guest" not in self.keys or len(self.events[other]) >= 12:
                raise ValueError("El otro dispositivo no está disponible.")
            event = {"type": op}
            if host and op == "ping" and not self.caller:
                if now-self.last_ping<30:
                    raise ValueError("Espere antes de repetir el aviso.")
                self.last_ping=now
                self.events[other].append(event)
                return {}
            if op in ("offer","answer"):
                sdp = data.get("sdp")
                if not isinstance(sdp,str) or len(sdp)>50000 or "m=audio " not in sdp:
                    raise ValueError("Audio inválido.")
                event["sdp"] = sdp
            if op == "offer" and not self.caller:
                self.caller = role
            elif op == "answer" and self.caller == other and not self.connected:
                self.connected = True
            elif op in ("reject","hangup") and self.caller:
                self.caller = None
                self.connected = False
            else:
                raise ValueError("La llamada ha cambiado. Vuelve a intentarlo.")
            self.events[other].append(event)
            return {}


pair = Pair()


def handle(req, host):
    origin = "http://127.0.0.1:8765" if host else PUBLIC
    if (req.path != "/signal" or req.headers.get("Origin") != origin or
            req.headers.get_content_type() != "application/json"):
        return req.send(403, {})
    try:
        import json
        size = int(req.headers.get("Content-Length", 0))
        if not 0 < size <= 64000:
            raise ValueError("Mensaje demasiado grande.")
        data = json.loads(req.rfile.read(size))
        if not isinstance(data, dict):
            raise ValueError("Mensaje inválido.")
        result = pair.process(data,host)
        if "url" in result:
            try:
                import segno
                buffer = io.BytesIO()
                segno.make(result["url"],micro=False).save(buffer,kind="svg",scale=4)
                result["qr"] = buffer.getvalue().decode()
            except ImportError:
                pass
    except (ValueError,OSError) as exc:
        return req.send(400,{"error":str(exc)})
    req.send(200,result)


def start(handler, root):
    class Guest(BaseHTTPRequestHandler):
        send = handler.send
        def do_GET(self):
            files = {"/incoming.js":("incoming.js","text/javascript"),"/":("guest.html","text/html"),"/calls.js":("calls.js","text/javascript"),
                     "/ui.css":("ui.css","text/css")}
            if self.path not in files:
                return self.send(404,{})
            name,mime=files[self.path]
            self.send(200,(root/name).read_bytes(),mime)

        def do_POST(self):
            handle(self,False)

        def log_message(self,*args):
            pass
    service = ThreadingHTTPServer(("127.0.0.1",8766),Guest)
    threading.Thread(target=service.serve_forever,daemon=True).start()
    return service
