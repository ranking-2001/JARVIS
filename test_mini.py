# -*- coding: utf-8 -*-
"""Comprobaciones de JARVIS Mini.

    python test_mini.py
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


def test_enter_emite_y_vacia_el_campo():
    import ui

    _qt()
    m = ui.JarvisMini("JARVIS")
    recibido = []
    m.enviado.connect(recibido.append)

    m.abrir()
    m._campo.setText("  pon música  ")
    m._enviar()

    assert recibido == ["pon música"], "debe recortar espacios y emitir una vez"
    assert m._campo.text() == "", "el campo debe quedar vacío tras enviar"
    assert m._estado_lbl.text() == "pensando…"


def test_campo_vacio_no_emite():
    import ui

    _qt()
    m = ui.JarvisMini("JARVIS")
    recibido = []
    m.enviado.connect(recibido.append)

    m.abrir()
    m._campo.setText("   ")
    m._enviar()
    assert recibido == [], "no debe mandar una orden en blanco"


def test_respuesta_se_muestra_y_crece():
    import ui

    _qt()
    m = ui.JarvisMini("JARVIS")
    m.abrir()
    alto_cerrado = m.height()
    assert not m._respuesta.isVisible()

    m.mostrar_respuesta("Reproduciendo TOM en Spotify.")
    assert m._respuesta.isVisible()
    assert m._respuesta.toPlainText() == "Reproduciendo TOM en Spotify."
    assert m.height() > alto_cerrado, "debe crecer al mostrar la respuesta"
    assert m._estado_lbl.text() == ""

    # Al reabrir vuelve a su tamaño compacto
    m.abrir()
    assert not m._respuesta.isVisible()
    assert m.height() == alto_cerrado


def test_escape_cierra():
    import ui
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QKeyEvent
    from PyQt6.QtCore import QEvent

    _qt()
    m = ui.JarvisMini("JARVIS")
    m.abrir()
    assert m.isVisible()

    m.keyPressEvent(
        QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Escape,
                  Qt.KeyboardModifier.NoModifier)
    )
    assert not m.isVisible()


def test_marcar_grabando_cambia_boton_y_estado():
    import ui

    _qt()
    m = ui.JarvisMini("JARVIS")
    m.abrir()
    assert m._micro_btn.text() == "🎤"

    m.marcar_grabando(True)
    assert m._micro_btn.text() == "⏹"
    assert m._estado_lbl.text() == "escuchando…"

    m.marcar_grabando(False)
    assert m._micro_btn.text() == "🎤"
    assert m._estado_lbl.text() == ""


def test_poner_texto_del_dictado():
    import ui

    _qt()
    m = ui.JarvisMini("JARVIS")
    m.abrir()
    m.poner_texto("busca vuelos a Madrid")
    assert m._campo.text() == "busca vuelos a Madrid"


def test_nombre_configurable():
    import ui

    _qt()
    m = ui.JarvisMini("JARVIS")
    assert m._titulo.text() == "JARVIS"
    m.poner_nombre("Viernes")
    assert m._titulo.text() == "VIERNES"


if __name__ == "__main__":
    test_enter_emite_y_vacia_el_campo()
    test_campo_vacio_no_emite()
    test_respuesta_se_muestra_y_crece()
    test_escape_cierra()
    test_marcar_grabando_cambia_boton_y_estado()
    test_poner_texto_del_dictado()
    test_nombre_configurable()
    print("OK — 7 comprobaciones de JARVIS Mini pasadas")
