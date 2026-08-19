# -*- coding: utf-8 -*-
"""
Dictado global de JARVIS.

Mantienes pulsado un atajo, hablas, lo sueltas, y el texto aparece donde
estuviera el cursor — Chrome, WhatsApp Web, VS Code, Word, lo que sea.

Cómo funciona el «mantener pulsado»
───────────────────────────────────
RegisterHotKey solo avisa de la pulsación, nunca de la soltada, así que no
sirve por sí solo para un push-to-talk. En cuanto salta el atajo arrancamos un
temporizador que consulta GetAsyncKeyState hasta detectar la soltada. Solo se
consulta mientras se está grabando, así que no hay sondeo continuo de fondo.

Pegado
──────
Se pega por portapapeles + Ctrl+V, no simulando el texto tecla a tecla: es
inmediato y no se atraganta con acentos ni con la ñ. El contenido anterior del
portapapeles se guarda antes y se restaura después.
"""
from __future__ import annotations

import sys
import threading
import time
from typing import Callable

import numpy as np
from PyQt6.QtCore import QObject, QTimer, pyqtSignal

_ES_WINDOWS = sys.platform == "win32"

FRECUENCIA = 16000          # lo que espera Whisper
_MAX_SEGUNDOS = 120         # tope duro: evita grabar sin fin si el atajo se atasca
_MIN_SEGUNDOS = 0.35        # por debajo de esto fue un roce, no una frase

ESTILOS = ("literal", "limpio", "profesional")
TRAS_DICTAR = ("pegar", "revisar", "copiar")


# ─────────────────────────── Teclado de Windows ─────────────────────────────

_VK_MODIFICADORES = {
    "ctrl": 0x11, "control": 0x11,
    "alt": 0x12,
    "shift": 0x10,
    "win": 0x5B,
}


def _vk_de_atajo(atajo: str) -> list[int]:
    """'ctrl+shift+space' -> [VK_CONTROL, VK_SHIFT, VK_SPACE]."""
    from core.tray import _TECLAS

    vks = []
    for parte in [p.strip().lower() for p in (atajo or "").split("+") if p.strip()]:
        if parte in _VK_MODIFICADORES:
            vks.append(_VK_MODIFICADORES[parte])
        elif len(parte) == 1 and (parte.isalpha() or parte.isdigit()):
            vks.append(ord(parte.upper()))
        elif parte in _TECLAS:
            vks.append(_TECLAS[parte])
    return vks


def _sigue_pulsada(vks: list[int]) -> bool:
    """True mientras TODAS las teclas del atajo sigan físicamente pulsadas."""
    if not _ES_WINDOWS or not vks:
        return False
    try:
        import ctypes

        estado = ctypes.windll.user32.GetAsyncKeyState
        return all(estado(vk) & 0x8000 for vk in vks)
    except Exception:
        return False


def ventana_al_frente() -> int:
    """HWND de la ventana con el foco. 0 si no se puede saber."""
    if not _ES_WINDOWS:
        return 0
    try:
        import ctypes

        return int(ctypes.windll.user32.GetForegroundWindow() or 0)
    except Exception:
        return 0


def devolver_el_foco(hwnd: int) -> bool:
    """Devuelve el foco a la ventana donde estaba el cursor al dictar.

    Hace falta en el modo de revision: al pulsar «Pegar» el foco esta en la
    ventanita de JARVIS, y sin esto el Ctrl+V no llegaria a la aplicacion
    destino.
    """
    if not _ES_WINDOWS or not hwnd:
        return False
    try:
        import ctypes

        user32 = ctypes.windll.user32
        if not user32.IsWindow(hwnd):
            return False
        user32.SetForegroundWindow(hwnd)
        time.sleep(0.08)
        return int(user32.GetForegroundWindow() or 0) == hwnd
    except Exception:
        return False


def _enviar_ctrl_v() -> bool:
    """Ctrl+V a la ventana que tenga el foco."""
    if not _ES_WINDOWS:
        return False
    try:
        import ctypes

        user32 = ctypes.windll.user32
        VK_CONTROL, VK_V = 0x11, 0x56
        KEYEVENTF_KEYUP = 0x0002

        user32.keybd_event(VK_CONTROL, 0, 0, 0)
        user32.keybd_event(VK_V, 0, 0, 0)
        user32.keybd_event(VK_V, 0, KEYEVENTF_KEYUP, 0)
        user32.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)
        return True
    except Exception:
        return False


# ───────────────────────────── Limpieza del texto ───────────────────────────

_INSTRUCCIONES = {
    "limpio": (
        "Limpia esta transcripción de voz en español. Corrige la puntuación, las "
        "mayúsculas y los errores evidentes de reconocimiento. Quita muletillas "
        "('eh', 'este', 'o sea') y palabras repetidas por titubeo. NO cambies el "
        "registro ni añadas nada que no se haya dicho. Responde solo con el texto "
        "corregido, sin comillas ni comentarios."
    ),
    "profesional": (
        "Reescribe esta transcripción de voz en español con un registro "
        "profesional y cortés, apto para un correo o un mensaje de trabajo. "
        "Corrige puntuación y mayúsculas, quita muletillas y titubeos, y escribe "
        "las horas y cifras en formato numérico. Mantén el significado y todos los "
        "datos exactos; no inventes información. Responde solo con el texto final, "
        "sin comillas ni comentarios."
    ),
}


def pulir_texto(texto: str, estilo: str, api_key: str) -> str:
    """Pasa la transcripción por Gemini. Si algo falla, devuelve el original."""
    if estilo == "literal" or not texto.strip() or not api_key:
        return texto
    instruccion = _INSTRUCCIONES.get(estilo)
    if not instruccion:
        return texto
    try:
        from google import genai

        cliente = genai.Client(api_key=api_key)
        r = cliente.models.generate_content(
            model="gemini-2.5-flash-lite",
            contents=f"{instruccion}\n\n---\n{texto}",
        )
        limpio = (r.text or "").strip()
        # Un resultado vacio o desproporcionado apunta a que el modelo divago
        if limpio and len(limpio) < len(texto) * 4:
            return limpio
    except Exception as e:
        print(f"[Dictado] No se pudo pulir el texto: {e}")
    return texto


# ────────────────────────────── Motor de dictado ────────────────────────────

class Dictado(QObject):
    """Graba mientras el atajo está pulsado, transcribe y entrega el texto."""

    estado      = pyqtSignal(str)    # 'grabando' | 'transcribiendo' | 'listo' | 'error'
    transcrito  = pyqtSignal(str)    # texto final
    aviso       = pyqtSignal(str)    # mensaje corto para el registro

    def __init__(self, atajo: str = "ctrl+shift+space",
                 modelo: str = "base",
                 estilo_fn: Callable[[], str] | None = None,
                 api_key_fn: Callable[[], str] | None = None,
                 parent=None):
        super().__init__(parent)
        self._vks       = _vk_de_atajo(atajo)
        self._modelo    = modelo
        # Se consultan en cada dictado: cambiar el estilo en Configuracion
        # surte efecto sin reiniciar.
        self._estilo_fn  = estilo_fn or (lambda: "literal")
        self._api_key_fn = api_key_fn or (lambda: "")
        self._stt       = None
        self._cargando  = False
        self._grabando  = False
        self._trozos: list[np.ndarray] = []
        self._stream    = None
        self._t0        = 0.0
        self.hwnd_destino = 0   # ventana que tenia el foco al empezar a dictar
        self.manual = False     # True = lo lanzo un boton, no el atajo

        self._vigilante = QTimer(self)
        self._vigilante.setInterval(30)
        self._vigilante.timeout.connect(self._comprobar_soltada)

    def cambiar_atajo(self, atajo: str) -> None:
        """Actualiza las teclas que se vigilan al soltar. Sin reiniciar nada."""
        self._vks = _vk_de_atajo(atajo)

    # ── carga perezosa del modelo ───────────────────────────────────────────

    def precargar(self) -> None:
        """Carga Whisper en segundo plano. La primera vez tarda unos segundos."""
        if self._stt is not None or self._cargando:
            return
        self._cargando = True

        def _cargar():
            try:
                from core.stt import WhisperSTT

                self._stt = WhisperSTT(self._modelo, language="es")
                self.aviso.emit("Dictado listo.")
            except Exception as e:
                self.aviso.emit(f"Dictado no disponible: {e}")
            finally:
                self._cargando = False

        threading.Thread(target=_cargar, daemon=True).start()

    # ── grabación ───────────────────────────────────────────────────────────

    def alternar(self) -> None:
        """Lo llama el atajo global. Empieza a grabar si no lo estaba ya."""
        if self._grabando:
            return
        self.manual = False
        self._iniciar()

    def iniciar_manual(self) -> bool:
        """Graba hasta que se llame a detener_manual().

        Lo usa el boton de microfono de JARVIS Mini: ahi no hay ninguna tecla
        mantenida que vigilar, asi que el ciclo lo cierra el segundo clic.
        """
        if self._grabando:
            return False
        self.manual = True
        self._iniciar(vigilar_teclas=False)
        return self._grabando

    def detener_manual(self) -> None:
        if self._grabando:
            self._detener()

    @property
    def grabando(self) -> bool:
        return self._grabando

    def _iniciar(self, vigilar_teclas: bool = True) -> None:
        if self._stt is None:
            self.precargar()
            self.aviso.emit("Cargando el modelo de voz, prueba en unos segundos…")
            return
        try:
            import sounddevice as sd
        except Exception as e:
            self.estado.emit("error")
            self.aviso.emit(f"Sin audio de entrada: {e}")
            return

        self._trozos = []
        self._t0 = time.monotonic()
        self.hwnd_destino = ventana_al_frente()

        def _entrada(datos, frames, tiempo, estado):
            if estado:
                pass  # subdesbordamientos puntuales no invalidan la grabacion
            self._trozos.append(datos.copy())

        try:
            self._stream = sd.InputStream(
                samplerate=FRECUENCIA, channels=1, dtype="float32", callback=_entrada
            )
            self._stream.start()
        except Exception as e:
            self._stream = None
            self.estado.emit("error")
            self.aviso.emit(f"No se pudo abrir el micrófono: {e}")
            return

        self._grabando = True
        self.estado.emit("grabando")
        if vigilar_teclas:
            self._vigilante.start()

    def _comprobar_soltada(self) -> None:
        pasado = time.monotonic() - self._t0
        if _sigue_pulsada(self._vks) and pasado < _MAX_SEGUNDOS:
            return
        self._vigilante.stop()
        self._detener()

    def _detener(self) -> None:
        if not self._grabando:
            return
        self._grabando = False
        duracion = time.monotonic() - self._t0

        try:
            if self._stream is not None:
                self._stream.stop()
                self._stream.close()
        except Exception:
            pass
        self._stream = None

        if duracion < _MIN_SEGUNDOS or not self._trozos:
            self.estado.emit("listo")
            return

        audio = np.concatenate(self._trozos, axis=0).flatten().astype(np.float32)
        self._trozos = []
        self.estado.emit("transcribiendo")
        threading.Thread(target=self._transcribir, args=(audio,), daemon=True).start()

    def _transcribir(self, audio: np.ndarray) -> None:
        try:
            texto = (self._stt.transcribe(audio) or "").strip()
        except Exception as e:
            self.estado.emit("error")
            self.aviso.emit(f"Fallo al transcribir: {e}")
            return
        if not texto:
            self.estado.emit("listo")
            self.aviso.emit("No se entendió nada.")
            return

        estilo = (self._estilo_fn() or "literal").lower()
        if estilo in ("limpio", "profesional"):
            texto = pulir_texto(texto, estilo, self._api_key_fn() or "")

        self.estado.emit("listo")
        self.transcrito.emit(texto)


# ────────────────────────── Portapapeles y pegado ───────────────────────────

def pegar_en_ventana_activa(texto: str, restaurar: bool = True,
                            hwnd: int = 0) -> bool:
    """Copia el texto, manda Ctrl+V y devuelve el portapapeles a como estaba.

    Si se pasa *hwnd*, primero devuelve el foco a esa ventana.
    """
    from PyQt6.QtWidgets import QApplication

    portapapeles = QApplication.clipboard()
    anterior = portapapeles.text()

    if hwnd:
        devolver_el_foco(hwnd)

    portapapeles.setText(texto)
    # Windows necesita un instante para que la ventana destino vea el cambio
    time.sleep(0.12)
    ok = _enviar_ctrl_v()

    if restaurar and anterior:
        def _devolver():
            try:
                QApplication.clipboard().setText(anterior)
            except Exception:
                pass

        QTimer.singleShot(700, _devolver)
    return ok


def copiar(texto: str) -> None:
    from PyQt6.QtWidgets import QApplication

    QApplication.clipboard().setText(texto)
