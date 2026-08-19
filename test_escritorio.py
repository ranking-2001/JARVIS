# -*- coding: utf-8 -*-
"""Comprobaciones de core/tray.py: atajos globales, icono y bandeja.

    python test_escritorio.py
"""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

_app = None


def _qt():
    global _app
    from PyQt6.QtWidgets import QApplication
    if _app is None:
        _app = QApplication.instance() or QApplication([])
    return _app


def test_parsear_atajo_validos():
    from core.tray import parsear_atajo

    MOD_ALT, MOD_CTRL, MOD_SHIFT = 0x0001, 0x0002, 0x0004

    assert parsear_atajo("ctrl+alt+m") == (MOD_CTRL | MOD_ALT, ord("M"))
    assert parsear_atajo("CTRL+ALT+J") == (MOD_CTRL | MOD_ALT, ord("J"))
    assert parsear_atajo(" ctrl + shift + space ") == (MOD_CTRL | MOD_SHIFT, 0x20)
    assert parsear_atajo("ctrl+f5") == (MOD_CTRL, 0x74)
    assert parsear_atajo("ctrl+alt+7") == (MOD_CTRL | MOD_ALT, ord("7"))


def test_parsear_atajo_rechaza_lo_peligroso():
    """Sin modificador no se registra: secuestrar 'M' a nivel global es inaceptable."""
    from core.tray import parsear_atajo

    assert parsear_atajo("m") is None, "tecla suelta debe rechazarse"
    assert parsear_atajo("space") is None
    assert parsear_atajo("") is None
    assert parsear_atajo(None) is None
    assert parsear_atajo("ctrl+") is None
    assert parsear_atajo("mayus+m") is None, "modificador desconocido debe rechazarse"
    assert parsear_atajo("ctrl+alt+noexiste") is None


def test_icono_existe_y_carga():
    from PyQt6.QtGui import QIcon
    from core.tray import ruta_icono

    _qt()
    ico = ruta_icono()
    assert ico.exists(), f"falta el icono en {ico}"
    assert not QIcon(str(ico)).isNull(), "el .ico no se puede cargar"


def test_bandeja_menu_y_estado_micro():
    """El menu cambia de texto segun el microfono este silenciado o no."""
    from PyQt6.QtWidgets import QMainWindow
    from core.tray import BandejaJarvis

    _qt()
    if not BandejaJarvis.disponible():
        print("   (bandeja no disponible en este entorno — comprobacion omitida)")
        return

    ventana = QMainWindow()
    pulsado = {"micro": 0, "config": 0, "salir": 0}
    b = BandejaJarvis(
        ventana,
        al_alternar_micro=lambda: pulsado.__setitem__("micro", pulsado["micro"] + 1),
        al_abrir_config=lambda: pulsado.__setitem__("config", pulsado["config"] + 1),
        al_salir=lambda: pulsado.__setitem__("salir", pulsado["salir"] + 1),
    )

    textos = [a.text() for a in b._menu.actions() if a.text()]
    assert "Abrir JARVIS" in textos
    assert "Salir completamente" in textos

    assert b._acc_micro.text() == "Silenciar micrófono"
    b.refrescar_micro(True)
    assert b._acc_micro.text() == "Activar micrófono"
    b.refrescar_micro(False)
    assert b._acc_micro.text() == "Silenciar micrófono"

    b._acc_micro.trigger()
    assert pulsado["micro"] == 1, "el menu debe llamar al callback del microfono"

    b.ocultar()


if __name__ == "__main__":
    test_parsear_atajo_validos()
    test_parsear_atajo_rechaza_lo_peligroso()
    test_icono_existe_y_carga()
    test_bandeja_menu_y_estado_micro()
    print("OK — comprobaciones de escritorio pasadas")
