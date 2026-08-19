# -*- coding: utf-8 -*-
"""
Integración de escritorio de JARVIS: icono de aplicación, bandeja del sistema
y atajos de teclado globales.

Tres piezas independientes, todas opcionales — si alguna falla, JARVIS sigue
arrancando igual. Ninguna añade dependencias: el icono y la bandeja son PyQt6,
y los atajos globales usan ctypes contra user32, que viene con Python.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable

from PyQt6.QtCore import QAbstractNativeEventFilter, QObject, pyqtSignal
from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtWidgets import QMenu, QSystemTrayIcon

_ES_WINDOWS = sys.platform == "win32"

# Identificador propio en la barra de tareas de Windows. Sin esto, Windows
# agrupa la ventana bajo python.exe y muestra el icono de Python.
_APP_ID = "Alberth.Jarvis.Asistente.1"


def ruta_icono() -> Path:
    return Path(__file__).resolve().parent.parent / "config" / "jarvis.ico"


def aplicar_icono(app, ventana=None) -> bool:
    """Pone el icono de JARVIS en la ventana y en la barra de tareas."""
    ico = ruta_icono()
    if not ico.exists():
        return False

    if _ES_WINDOWS:
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(_APP_ID)
        except Exception:
            pass  # solo afecta al agrupado en la barra de tareas

    icono = QIcon(str(ico))
    if icono.isNull():
        return False
    app.setWindowIcon(icono)
    if ventana is not None:
        ventana.setWindowIcon(icono)
    return True


# ─────────────────────────── Atajos globales ────────────────────────────────

_MODIFICADORES = {
    "alt":   0x0001,
    "ctrl":  0x0002,
    "control": 0x0002,
    "shift": 0x0004,
    "win":   0x0008,
}
_MOD_NOREPEAT = 0x4000
_WM_HOTKEY    = 0x0312

# Teclas no alfanuméricas admitidas en la configuración
_TECLAS = {
    "space": 0x20, "esc": 0x1B, "escape": 0x1B, "tab": 0x09,
    "enter": 0x0D, "return": 0x0D, "insert": 0x2D, "delete": 0x2E,
    **{f"f{i}": 0x6F + i for i in range(1, 13)},   # F1..F12 = 0x70..0x7B
}


def parsear_atajo(texto: str) -> tuple[int, int] | None:
    """'ctrl+alt+m' -> (modificadores, codigo_de_tecla). None si no se entiende."""
    partes = [p.strip().lower() for p in (texto or "").split("+") if p.strip()]
    if not partes:
        return None

    mods, tecla = 0, None
    for p in partes[:-1]:
        if p not in _MODIFICADORES:
            return None
        mods |= _MODIFICADORES[p]

    ultima = partes[-1]
    if len(ultima) == 1 and (ultima.isalpha() or ultima.isdigit()):
        tecla = ord(ultima.upper())
    elif ultima in _TECLAS:
        tecla = _TECLAS[ultima]

    if tecla is None or mods == 0:
        return None   # exigimos al menos un modificador: evita secuestrar teclas sueltas
    return mods, tecla


class AtajosGlobales(QObject, QAbstractNativeEventFilter):
    """Atajos que funcionan con JARVIS minimizado, oculto o sin foco.

    Solo Windows. En otros sistemas el registro devuelve False y no pasa nada
    más — la aplicación funciona igual, sin atajos globales.
    """

    disparado = pyqtSignal(str)   # nombre logico del atajo

    def __init__(self, parent=None):
        QObject.__init__(self, parent)
        QAbstractNativeEventFilter.__init__(self)
        self._por_id: dict[int, str] = {}
        self._siguiente_id = 1
        self._instalado = False

    def registrar(self, nombre: str, atajo: str) -> bool:
        if not _ES_WINDOWS:
            return False
        combinacion = parsear_atajo(atajo)
        if combinacion is None:
            return False
        mods, tecla = combinacion

        try:
            import ctypes

            hotkey_id = self._siguiente_id
            ok = ctypes.windll.user32.RegisterHotKey(
                None, hotkey_id, mods | _MOD_NOREPEAT, tecla
            )
            if not ok:
                # Otra aplicación ya se quedó con esa combinación
                return False
            self._por_id[hotkey_id] = nombre
            self._siguiente_id += 1
        except Exception:
            return False

        if not self._instalado:
            from PyQt6.QtWidgets import QApplication

            app = QApplication.instance()
            if app is not None:
                app.installNativeEventFilter(self)
                self._instalado = True
        return True

    def liberar(self) -> None:
        if not _ES_WINDOWS or not self._por_id:
            return
        try:
            import ctypes

            for hotkey_id in list(self._por_id):
                ctypes.windll.user32.UnregisterHotKey(None, hotkey_id)
        except Exception:
            pass
        self._por_id.clear()

    # Qt entrega aquí todos los mensajes nativos del hilo, incluido WM_HOTKEY
    def nativeEventFilter(self, tipo, mensaje):
        if not _ES_WINDOWS or not self._por_id:
            return False, 0
        try:
            import ctypes
            import ctypes.wintypes as wt

            msg = ctypes.cast(int(mensaje), ctypes.POINTER(wt.MSG)).contents
            if msg.message == _WM_HOTKEY:
                nombre = self._por_id.get(int(msg.wParam))
                if nombre:
                    self.disparado.emit(nombre)
                    return True, 0
        except Exception:
            pass
        return False, 0


# ────────────────────────── Bandeja del sistema ─────────────────────────────

class BandejaJarvis(QObject):
    """Icono junto al reloj con menú de acciones rápidas."""

    def __init__(
        self,
        ventana,
        al_alternar_micro: Callable[[], None],
        al_abrir_config: Callable[[], None],
        al_salir: Callable[[], None],
        al_abrir_atajos: Callable[[], None] | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self._ventana = ventana
        self._al_alternar_micro = al_alternar_micro

        ico = ruta_icono()
        icono = QIcon(str(ico)) if ico.exists() else ventana.windowIcon()
        self.tray = QSystemTrayIcon(icono, parent or ventana)
        self.tray.setToolTip("JARVIS")

        menu = QMenu()
        self._acc_abrir = QAction("Abrir JARVIS", menu)
        self._acc_abrir.triggered.connect(self.mostrar_ventana)
        menu.addAction(self._acc_abrir)

        self._acc_micro = QAction("Silenciar micrófono", menu)
        self._acc_micro.triggered.connect(self._alternar_micro)
        menu.addAction(self._acc_micro)

        menu.addSeparator()

        acc_cfg = QAction("Configuración", menu)
        acc_cfg.triggered.connect(al_abrir_config)
        menu.addAction(acc_cfg)

        if al_abrir_atajos is not None:
            acc_atajos = QAction("Atajos de teclado", menu)
            acc_atajos.triggered.connect(al_abrir_atajos)
            menu.addAction(acc_atajos)

        menu.addSeparator()

        acc_salir = QAction("Salir completamente", menu)
        acc_salir.triggered.connect(al_salir)
        menu.addAction(acc_salir)

        self._menu = menu           # hay que conservar la referencia o Qt lo destruye
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._al_activar)
        self.tray.show()

    @staticmethod
    def disponible() -> bool:
        return QSystemTrayIcon.isSystemTrayAvailable()

    def _al_activar(self, motivo):
        if motivo in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.mostrar_ventana()

    def _alternar_micro(self):
        self._al_alternar_micro()

    def mostrar_ventana(self):
        v = self._ventana
        v.showNormal()
        v.raise_()
        v.activateWindow()

    def refrescar_micro(self, silenciado: bool):
        self._acc_micro.setText(
            "Activar micrófono" if silenciado else "Silenciar micrófono"
        )
        self.tray.setToolTip("JARVIS — micrófono silenciado" if silenciado else "JARVIS")

    def avisar(self, titulo: str, mensaje: str):
        try:
            self.tray.showMessage(titulo, mensaje, self.tray.icon(), 2500)
        except Exception:
            pass

    def ocultar(self):
        self.tray.hide()
