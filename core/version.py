# -*- coding: utf-8 -*-
"""Fuente única de versión de JARVIS.

El número vive en el fichero VERSION de la raíz. La interfaz, el instalador y
la publicación en GitHub leen de ahí, para no acabar con una versión en el
título, otra en el «Acerca de» y una tercera en la Release.

La generación (MARK) es un homenaje a las armaduras de Iron Man y marca saltos
grandes de capacidad; SemVer sigue llevando la cuenta real de las entregas.
"""
from __future__ import annotations

from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

# generación -> (número romano, nombre en clave, versión en la que entró)
GENERACIONES = [
    ("I",   "PROTOTYPE",   "0.1.0"),
    ("II",  "INTEGRATION", "0.5.0"),
    ("III", "TRANSLATION", "0.7.0"),
    ("IV",  "DESKTOP",     "0.8.0"),
    ("V",   "SHORTCUTS",   "0.9.0"),
    ("VI",  "DICTATION",   "0.9.5"),
    ("VII",  "AUTONOMOUS",  "1.0.0"),
    ("VIII", "WORKSPACE",   "1.1.0"),
    ("IX",   "AUTOMATION",  "1.2.0"),
]

MARK, NOMBRE_CLAVE, _ = GENERACIONES[-1]


def version() -> str:
    try:
        return (RAIZ / "VERSION").read_text(encoding="utf-8").strip() or "0.0.0"
    except Exception:
        return "0.0.0"


def etiqueta() -> str:
    """'MARK VII' — lo que se ve junto al nombre en la interfaz."""
    return f"MARK {MARK}"


def completa() -> str:
    """'MARK VII · AUTONOMOUS · v1.0.0' — para el Acerca de y los informes."""
    return f"MARK {MARK} · {NOMBRE_CLAVE} · v{version()}"
