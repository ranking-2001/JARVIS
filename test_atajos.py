# -*- coding: utf-8 -*-
"""Comprobaciones del sistema de atajos configurables.

    python test_atajos.py
"""
import json
import os
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

_app = None


def _qt():
    global _app
    from PyQt6.QtWidgets import QApplication
    if _app is None:
        _app = QApplication.instance() or QApplication([])
    return _app


def test_normalizar_ordena_modificadores():
    from core.hotkeys import normalizar

    assert normalizar("Alt+Ctrl+K") == "ctrl+alt+k"
    assert normalizar("SHIFT+CONTROL+space") == "ctrl+shift+space"
    assert normalizar("ctrl+alt+j") == normalizar("Alt + Ctrl + J")
    assert normalizar("") == ""


def test_migracion_desde_claves_planas():
    """Las claves antiguas deben respetarse al migrar, no perderse."""
    from core.hotkeys import cargar, necesita_migracion

    viejo = {
        "gemini_api_key": "AIzaLoQueSea",
        "hotkey_mute": "ctrl+alt+p",
        "hotkey_window": "ctrl+alt+w",
        "hotkey_dictation": "ctrl+shift+d",
    }
    assert necesita_migracion(viejo)

    atajos = cargar(viejo)
    assert atajos["toggle_microphone"]["keys"] == "ctrl+alt+p"
    assert atajos["toggle_window"]["keys"] == "ctrl+alt+w"
    assert atajos["dictation"]["keys"] == "ctrl+shift+d"
    # Las acciones que no existian en el formato viejo llegan con su valor por defecto
    assert atajos["interrupt"]["keys"] == "ctrl+alt+x"


def test_seccion_nueva_manda_sobre_la_vieja():
    from core.hotkeys import cargar

    mixto = {
        "hotkey_mute": "ctrl+alt+p",
        "hotkeys": {"toggle_microphone": {"enabled": False, "keys": "ctrl+alt+z"}},
    }
    atajos = cargar(mixto)
    assert atajos["toggle_microphone"]["keys"] == "ctrl+alt+z"
    assert atajos["toggle_microphone"]["enabled"] is False


def test_guardar_borra_las_claves_planas():
    from core.hotkeys import cargar, guardar

    d = Path(tempfile.mkdtemp())
    ruta = d / "api_keys.json"
    ruta.write_text(json.dumps({
        "gemini_api_key": "AIzaLoQueSea",
        "assistant_name": "JARVIS",
        "hotkey_mute": "ctrl+alt+p",
        "hotkey_window": "ctrl+alt+w",
    }), encoding="utf-8")

    guardar(ruta, cargar(json.loads(ruta.read_text(encoding="utf-8"))))
    final = json.loads(ruta.read_text(encoding="utf-8"))

    assert "hotkey_mute" not in final, "la clave plana debe desaparecer"
    assert "hotkey_window" not in final
    assert final["hotkeys"]["toggle_microphone"]["keys"] == "ctrl+alt+p", \
        "el valor migrado debe conservarse"
    assert final["gemini_api_key"] == "AIzaLoQueSea", "no debe tocar lo demás"
    assert final["assistant_name"] == "JARVIS"


def test_conflictos():
    from core.hotkeys import conflictos, por_defecto

    limpio = por_defecto()
    assert conflictos(limpio) == {}, "los valores por defecto no deben chocar"

    choca = por_defecto()
    choca["interrupt"]["keys"] = "alt+ctrl+j"   # mismo que toggle_window, otro orden
    detectado = conflictos(choca)
    assert "interrupt" in detectado
    assert detectado["interrupt"] == "toggle_window"

    # Un atajo desactivado no puede chocar con nada
    choca["interrupt"]["enabled"] = False
    assert conflictos(choca) == {}


def test_panel_bloquea_guardado_con_conflicto():
    import ui
    from core.hotkeys import por_defecto

    _qt()
    atajos = por_defecto()
    ov = ui.AtajosOverlay(atajos)
    assert ov._b_guardar.isEnabled(), "sin conflictos debe dejar guardar"

    cap, _chk = ov._filas["interrupt"]
    cap.poner("ctrl+alt+j")          # ya usado por toggle_window
    ov._cambio("interrupt")
    assert not ov._b_guardar.isEnabled(), "con conflicto no debe dejar guardar"
    assert "choca" in ov._aviso.text()

    ov._restaurar()
    assert ov._b_guardar.isEnabled(), "restaurar debe resolver el conflicto"


def test_panel_emite_lo_editado():
    import ui
    from core.hotkeys import por_defecto

    _qt()
    ov = ui.AtajosOverlay(por_defecto())
    recibido = {}
    ov.guardado.connect(recibido.update)

    cap, chk = ov._filas["toggle_microphone"]
    cap.poner("ctrl+shift+f9")
    chk.setChecked(False)
    ov._guardar()

    assert recibido["toggle_microphone"]["keys"] == "ctrl+shift+f9"
    assert recibido["toggle_microphone"]["enabled"] is False


def test_todas_las_acciones_tienen_efecto():
    from core.hotkeys import ACCIONES, implementada

    for nombre in ACCIONES:
        assert implementada(nombre), f"{nombre} figura sin efecto"


def test_talk_viene_desactivado():
    """Ctrl+Space lo usan Windows y los editores: no se registra sin permiso."""
    from core.hotkeys import por_defecto

    d = por_defecto()
    assert d["talk"]["keys"] == "ctrl+space"
    assert d["talk"]["enabled"] is False, "no debe robar Ctrl+Space de fábrica"
    assert d["mini_mode"]["enabled"] is True


if __name__ == "__main__":
    test_normalizar_ordena_modificadores()
    test_migracion_desde_claves_planas()
    test_seccion_nueva_manda_sobre_la_vieja()
    test_guardar_borra_las_claves_planas()
    test_conflictos()
    test_panel_bloquea_guardado_con_conflicto()
    test_panel_emite_lo_editado()
    test_todas_las_acciones_tienen_efecto()
    test_talk_viene_desactivado()
    print("OK — 9 comprobaciones de atajos pasadas")
