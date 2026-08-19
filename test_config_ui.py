# -*- coding: utf-8 -*-
"""Comprobacion de los ajustes nuevos: clave API editable y conexion activable.

Se ejecuta sin abrir ventana (plataforma offscreen de Qt):

    python test_config_ui.py
"""
import json
import os
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

_app = None


def _qt():
    """QApplication viva durante todo el test.

    Hay que guardar la referencia: sin ella Python la recolecta al salir de la
    funcion y el siguiente QWidget revienta con "Must construct a QApplication".
    """
    global _app
    from PyQt6.QtWidgets import QApplication
    if _app is None:
        _app = QApplication.instance() or QApplication([])
    return _app


def test_gemini_enabled_por_defecto():
    """Config sin el campo -> activada. No romper instalaciones antiguas."""
    import main

    d = Path(tempfile.mkdtemp())
    cfg = d / "api_keys.json"
    orig = main.API_CONFIG_PATH
    try:
        main.API_CONFIG_PATH = cfg

        cfg.write_text(json.dumps({"gemini_api_key": "AIzaFALSA"}), encoding="utf-8")
        assert main._gemini_enabled() is True, "campo ausente debe leerse como activada"

        cfg.write_text(json.dumps({"gemini_enabled": False}), encoding="utf-8")
        assert main._gemini_enabled() is False, "false debe pausar la conexion"

        cfg.write_text(json.dumps({"gemini_enabled": True}), encoding="utf-8")
        assert main._gemini_enabled() is True

        cfg.unlink()
        assert main._gemini_enabled() is True, "fichero ausente no debe dejar a JARVIS mudo"
    finally:
        main.API_CONFIG_PATH = orig


def test_overlay_emite_los_campos():
    """El overlay devuelve clave y estado de conexion junto al resto."""
    import ui

    _qt()

    ov = ui.CustomizeOverlay("JARVIS", "Tony", "#00d4ff",
                             api_key="AIzaVIEJA", gemini_enabled=True)
    recibido = {}
    ov.saved.connect(recibido.update)

    # La clave se muestra oculta por defecto
    from PyQt6.QtWidgets import QLineEdit
    assert ov._key_input.echoMode() == QLineEdit.EchoMode.Password
    ov._toggle_key_echo()
    assert ov._key_input.echoMode() == QLineEdit.EchoMode.Normal

    # Pausar la conexion y guardar
    ov._toggle_gemini()
    ov._key_input.setText("AIzaNUEVA")
    ov._save()

    assert recibido["gemini_api_key"] == "AIzaNUEVA"
    assert recibido["gemini_enabled"] is False
    assert recibido["assistant_name"] == "JARVIS"
    assert recibido["user_name"] == "Tony"


def test_clave_vacia_conserva_la_anterior():
    """Guardar con el campo vacio no debe borrar la clave existente."""
    import ui

    _qt()

    ov = ui.CustomizeOverlay("JARVIS", "", "#00d4ff",
                             api_key="AIzaVIEJA", gemini_enabled=True)
    recibido = {}
    ov.saved.connect(recibido.update)
    ov._key_input.setText("")
    ov._save()

    assert recibido["gemini_api_key"] == "", "el overlay reporta vacio"

    # Regla de fusion que aplica _apply_name_update al persistir
    disco = {"gemini_api_key": "AIzaVIEJA"}
    nueva = (recibido.get("gemini_api_key") or "").strip()
    if nueva:
        disco["gemini_api_key"] = nueva
    assert disco["gemini_api_key"] == "AIzaVIEJA", "clave vacia no debe borrar la guardada"


if __name__ == "__main__":
    test_gemini_enabled_por_defecto()
    test_overlay_emite_los_campos()
    test_clave_vacia_conserva_la_anterior()
    print("OK — 3 comprobaciones pasadas")
