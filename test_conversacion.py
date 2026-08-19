# -*- coding: utf-8 -*-
"""Comprobaciones del panel de conversación y del reparto del registro.

    python test_conversacion.py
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


def test_panel_diferencia_hablantes():
    import ui

    _qt()
    c = ui.ConversacionPanel("JARVIS")
    assert not c.isVisible(), "vacío debe estar oculto"

    c.anadir("tu", "Pon TOM en Spotify.")
    c.anadir("ia", "Reproduciendo TOM en Spotify, señor.")

    texto = c._vista.toPlainText()
    assert "TÚ" in texto and "JARVIS" in texto
    assert "Pon TOM en Spotify." in texto
    assert c.cuantos() == 2
    assert c.isVisible(), "debe aparecer con el primer mensaje"


def test_panel_ignora_vacios():
    import ui

    _qt()
    c = ui.ConversacionPanel("JARVIS")
    c.anadir("tu", "   ")
    c.anadir("ia", "")
    assert c.cuantos() == 0
    assert not c.isVisible()


def test_panel_escapa_html():
    """Un mensaje con <b> no debe convertirse en formato ni romper la vista."""
    import ui

    _qt()
    c = ui.ConversacionPanel("JARVIS")
    c.anadir("tu", "compara <b>esto</b> & aquello")
    texto = c._vista.toPlainText()
    assert "<b>esto</b>" in texto, "las etiquetas deben verse literales"
    assert "&" in texto


def test_panel_limpiar():
    import ui

    _qt()
    c = ui.ConversacionPanel("JARVIS")
    c.anadir("tu", "hola")
    c.limpiar()
    assert c.cuantos() == 0
    assert not c.isVisible()
    assert c._vista.toPlainText().strip() == ""


def test_nombre_del_asistente():
    import ui

    _qt()
    c = ui.ConversacionPanel("JARVIS")
    c.poner_nombre("Viernes")
    c.anadir("ia", "A sus órdenes.")
    assert "VIERNES" in c._vista.toPlainText()


def test_reparto_conversacion_vs_registro():
    """La traza técnica no debe colarse en la conversación, ni al revés."""
    import ui

    _qt()
    w = ui.MainWindow("face.png")

    conversacion = []
    tecnico = []
    w._conversacion.anadir = lambda quien, txt: conversacion.append((quien, txt.strip()))
    w._log.append_log = lambda txt: tecnico.append(txt)

    w._encaminar_log("Tú: Busca vuelos a Madrid.")
    w._encaminar_log("JARVIS: Encontré 8 opciones, señor.")
    w._encaminar_log("SYS: Inicializado. SO=WINDOWS.")
    w._encaminar_log("ERR: web_search — tiempo agotado")
    w._encaminar_log("[Buscar:news] vuelos madrid")

    assert conversacion == [
        ("tu", "Busca vuelos a Madrid."),
        ("ia", "Encontré 8 opciones, señor."),
    ], f"conversación mal repartida: {conversacion}"

    assert len(tecnico) == 3, f"el registro debe quedarse con 3 líneas: {tecnico}"
    assert all("Tú:" not in t and "JARVIS:" not in t for t in tecnico), \
        "la conversación no debe duplicarse en el registro"


def test_reparto_respeta_nombre_personalizado():
    import ui

    _qt()
    w = ui.MainWindow("face.png")
    w._assistant_name = "Viernes"

    conversacion = []
    w._conversacion.anadir = lambda quien, txt: conversacion.append((quien, txt.strip()))
    w._log.append_log = lambda txt: None

    w._encaminar_log("Viernes: Listo, señor.")
    assert conversacion == [("ia", "Listo, señor.")]


if __name__ == "__main__":
    test_panel_diferencia_hablantes()
    test_panel_ignora_vacios()
    test_panel_escapa_html()
    test_panel_limpiar()
    test_nombre_del_asistente()
    test_reparto_conversacion_vs_registro()
    test_reparto_respeta_nombre_personalizado()
    print("OK — 7 comprobaciones de conversación pasadas")
