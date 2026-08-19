# -*- coding: utf-8 -*-
"""Comprobaciones del dictado global.

Nunca se envia un Ctrl+V real: se sustituye por un doble para no pegar texto
en la ventana que tengas delante mientras corren las pruebas.

    python test_dictado.py
"""
import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

_app = None


def _qt():
    global _app
    from PyQt6.QtWidgets import QApplication
    if _app is None:
        _app = QApplication.instance() or QApplication([])
    return _app


def _bombear(segundos: float):
    """Deja correr el bucle de Qt para que disparen los QTimer."""
    from PyQt6.QtWidgets import QApplication
    fin = time.monotonic() + segundos
    while time.monotonic() < fin:
        QApplication.processEvents()
        time.sleep(0.01)


def test_vk_de_atajo():
    from core.dictation import _vk_de_atajo

    VK_CTRL, VK_SHIFT, VK_ALT, VK_SPACE = 0x11, 0x10, 0x12, 0x20

    assert _vk_de_atajo("ctrl+shift+space") == [VK_CTRL, VK_SHIFT, VK_SPACE]
    assert _vk_de_atajo("CTRL+ALT+D") == [VK_CTRL, VK_ALT, ord("D")]
    assert _vk_de_atajo("ctrl+f9") == [VK_CTRL, 0x78]
    assert _vk_de_atajo("") == []


def test_pulir_no_toca_el_literal():
    """Sin clave o en modo literal devuelve el texto tal cual, sin llamar a la red."""
    from core.dictation import pulir_texto

    original = "hola pedro este mañana nos vemos"
    assert pulir_texto(original, "literal", "AIzaLoQueSea") == original
    assert pulir_texto(original, "limpio", "") == original, "sin clave, no debe fallar"
    assert pulir_texto("", "limpio", "AIzaLoQueSea") == ""
    assert pulir_texto(original, "inventado", "AIzaLoQueSea") == original


def test_portapapeles_se_restaura():
    """Pegar no debe dejarte el portapapeles pisado."""
    from PyQt6.QtWidgets import QApplication
    import core.dictation as d

    _qt()
    QApplication.clipboard().setText("CONTENIDO PREVIO DEL USUARIO")

    enviados = []
    original = d._enviar_ctrl_v
    d._enviar_ctrl_v = lambda: (enviados.append(1), True)[1]
    try:
        d.pegar_en_ventana_activa("texto dictado", restaurar=True)
        assert enviados == [1], "debe intentar pegar exactamente una vez"
        # Justo despues de pegar, el portapapeles lleva la transcripcion
        assert QApplication.clipboard().text() == "texto dictado"
        # Y pasado el margen vuelve lo que habia antes
        _bombear(1.2)
        assert QApplication.clipboard().text() == "CONTENIDO PREVIO DEL USUARIO", \
            "el portapapeles del usuario debe recuperarse"
    finally:
        d._enviar_ctrl_v = original


def test_ventana_revision():
    import ui
    from PyQt6.QtWidgets import QApplication
    import core.dictation as d

    _qt()
    QApplication.clipboard().setText("PREVIO")

    v = ui.RevisionDictado()
    v.mostrar("Buenos días, confirmo la reunión.", hwnd=0)
    assert v._campo.toPlainText() == "Buenos días, confirmo la reunión."

    # Editar antes de pegar debe respetarse
    v._campo.setPlainText("Buenos días, confirmo la reunión de mañana.")

    enviados = []
    original = d._enviar_ctrl_v
    d._enviar_ctrl_v = lambda: (enviados.append(1), True)[1]
    try:
        v._pegar()
        assert enviados == [1]
        assert QApplication.clipboard().text() == \
            "Buenos días, confirmo la reunión de mañana."
        assert not v.isVisible(), "debe cerrarse al pegar"
    finally:
        d._enviar_ctrl_v = original
        _bombear(1.2)


def test_cancelar_no_toca_el_portapapeles():
    import ui
    from PyQt6.QtWidgets import QApplication

    _qt()
    QApplication.clipboard().setText("NO ME TOQUES")

    v = ui.RevisionDictado()
    v.mostrar("algo dictado", hwnd=0)
    v.hide()
    assert QApplication.clipboard().text() == "NO ME TOQUES"


if __name__ == "__main__":
    test_vk_de_atajo()
    test_pulir_no_toca_el_literal()
    test_portapapeles_se_restaura()
    test_ventana_revision()
    test_cancelar_no_toca_el_portapapeles()
    print("OK — comprobaciones de dictado pasadas")
