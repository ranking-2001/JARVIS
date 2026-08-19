# -*- coding: utf-8 -*-
"""
Esquema y persistencia de los atajos globales de JARVIS.

Todo vive bajo una única sección `hotkeys` de config/api_keys.json:

    "hotkeys": {
        "toggle_window": { "enabled": true, "keys": "ctrl+alt+j" },
        ...
    }

Las claves planas antiguas (`hotkey_mute`, `hotkey_window`, `hotkey_dictation`)
se migran solas la primera vez y se borran, para no acabar con quince
propiedades sueltas por el JSON.
"""
from __future__ import annotations

import json
from pathlib import Path

# nombre interno -> (etiqueta visible, atajo por defecto, activado de fábrica)
#
# «talk» viene desactivado a propósito: Ctrl+Space lo usan el conmutador de
# idioma de Windows y el autocompletado de casi todos los editores, y
# RegisterHotKey se lo quitaría a esas aplicaciones en todo el sistema.
# Está listo para usarse — basta marcar la casilla en Configuración → Atajos.
ACCIONES: dict[str, tuple[str, str, bool]] = {
    "toggle_window":     ("Mostrar / ocultar JARVIS",      "ctrl+alt+j",       True),
    "toggle_microphone": ("Activar / silenciar micrófono", "ctrl+alt+m",       True),
    "dictation":         ("Dictado (mantener pulsado)",    "ctrl+shift+space", True),
    "interrupt":         ("Cancelar respuesta",            "ctrl+alt+x",       True),
    "talk":              ("Hablar con JARVIS (Mini)",      "ctrl+space",       False),
    "mini_mode":         ("JARVIS Mini",                   "ctrl+alt+space",   True),
}

# Equivalencia con el formato plano anterior
_ANTIGUAS = {
    "hotkey_window":     "toggle_window",
    "hotkey_mute":       "toggle_microphone",
    "hotkey_dictation":  "dictation",
}


def por_defecto() -> dict[str, dict]:
    return {
        nombre: {"enabled": activo, "keys": teclas}
        for nombre, (_, teclas, activo) in ACCIONES.items()
    }


def cargar(cfg: dict) -> dict[str, dict]:
    """Devuelve los atajos completos, rellenando lo que falte y migrando lo viejo."""
    atajos = por_defecto()

    # 1) formato plano antiguo
    for vieja, nombre in _ANTIGUAS.items():
        valor = (cfg.get(vieja) or "").strip()
        if valor:
            atajos[nombre]["keys"] = valor

    # 2) sección nueva: manda sobre lo anterior
    seccion = cfg.get("hotkeys")
    if isinstance(seccion, dict):
        for nombre, datos in seccion.items():
            if nombre not in atajos or not isinstance(datos, dict):
                continue
            teclas = (datos.get("keys") or "").strip()
            if teclas:
                atajos[nombre]["keys"] = teclas
            if "enabled" in datos:
                atajos[nombre]["enabled"] = bool(datos["enabled"])

    return atajos


def necesita_migracion(cfg: dict) -> bool:
    return any(v in cfg for v in _ANTIGUAS) or "hotkeys" not in cfg


def guardar(ruta: Path, atajos: dict[str, dict]) -> None:
    """Escribe la sección `hotkeys` y limpia las claves planas antiguas."""
    try:
        cfg = json.loads(Path(ruta).read_text(encoding="utf-8"))
    except Exception:
        cfg = {}

    cfg["hotkeys"] = {
        nombre: {
            "enabled": bool(datos.get("enabled", True)),
            "keys": (datos.get("keys") or "").strip().lower(),
        }
        for nombre, datos in atajos.items()
        if nombre in ACCIONES
    }
    for vieja in _ANTIGUAS:
        cfg.pop(vieja, None)

    Path(ruta).write_text(json.dumps(cfg, indent=4), encoding="utf-8")


def normalizar(teclas: str) -> str:
    """'Alt+Ctrl+K' -> 'ctrl+alt+k'. Orden fijo para poder comparar atajos."""
    orden = ["ctrl", "alt", "shift", "win"]
    partes = [p.strip().lower() for p in (teclas or "").split("+") if p.strip()]
    if not partes:
        return ""
    partes = ["ctrl" if p == "control" else p for p in partes]
    mods = [m for m in orden if m in partes]
    resto = [p for p in partes if p not in orden]
    return "+".join(mods + resto)


def conflictos(atajos: dict[str, dict]) -> dict[str, str]:
    """{accion: accion_que_ya_usa_esa_combinacion}. Solo mira las activadas."""
    visto: dict[str, str] = {}
    choques: dict[str, str] = {}
    for nombre, datos in atajos.items():
        if not datos.get("enabled", True):
            continue
        clave = normalizar(datos.get("keys", ""))
        if not clave:
            continue
        if clave in visto:
            choques[nombre] = visto[clave]
        else:
            visto[clave] = nombre
    return choques


def etiqueta(nombre: str) -> str:
    return ACCIONES.get(nombre, (nombre, "", True))[0]


# Acciones sin efecto todavia: se muestran en gris y no se registran.
PENDIENTES: set[str] = set()


def implementada(nombre: str) -> bool:
    return nombre in ACCIONES and nombre not in PENDIENTES


def bonita(teclas: str) -> str:
    """'ctrl+alt+j' -> 'Ctrl + Alt + J', para enseñarlo en pantalla."""
    nombres = {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift", "win": "Win",
               "space": "Space", "esc": "Esc", "tab": "Tab", "enter": "Enter",
               "insert": "Insert", "delete": "Supr"}
    partes = normalizar(teclas).split("+")
    if partes == [""]:
        return "—"
    return " + ".join(nombres.get(p, p.upper()) for p in partes)
