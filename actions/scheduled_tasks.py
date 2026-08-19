# -*- coding: utf-8 -*-
"""
Herramienta de tareas programadas — JARVIS crea, lista y cancela por voz.

A diferencia de `reminder.py`, que registra un aviso único en el programador de
tareas de Windows, esto son órdenes recurrentes que ejecuta el propio JARVIS:
al vencer, el texto entra en la sesión como si se lo hubieras dicho tú.

    «Todos los días a las nueve dime el tiempo de Madrid»
    «Cada dos horas recuérdame estirar»
"""
from __future__ import annotations

from core.scheduler import Programador

_programador: Programador | None = None


def registrar_programador(p: Programador) -> None:
    """Lo llama main.py al arrancar, para que la herramienta tenga a quién pedirle."""
    global _programador
    _programador = p


def _sin_programador() -> str:
    return "El programador de tareas no está disponible en esta sesión."


def scheduled_tasks(parameters: dict, player=None) -> str:
    """
    action : create | list | cancel | pause | resume
    text   : lo que JARVIS debe hacer al vencer la tarea
    kind   : cron | interval | once
    value  : expresión cron, segundos de intervalo, o fecha ISO
    name   : nombre corto opcional
    id     : identificador, para cancel / pause / resume
    """
    if _programador is None:
        return _sin_programador()

    p = parameters or {}
    accion = (p.get("action") or "list").strip().lower()

    # El modelo razona en inglés; los tipos internos van en español
    tipos = {"cron": "cron", "interval": "intervalo", "once": "una_vez",
             "intervalo": "intervalo", "una_vez": "una_vez"}

    if accion == "create":
        tipo = tipos.get((p.get("kind") or "cron").strip().lower())
        if tipo is None:
            return "Tipo no válido. Usa cron, interval u once."

        r = _programador.crear(
            texto=(p.get("text") or "").strip(),
            tipo=tipo,
            valor=str(p.get("value") or "").strip(),
            nombre=(p.get("name") or "").strip(),
        )
        if isinstance(r, str):
            return r
        if player:
            player.write_log(f"[Tareas] Programada: {r.nombre} — {r.descripcion()}")
        return f"Tarea programada: «{r.nombre}», {r.descripcion()}. Identificador {r.id}."

    if accion == "list":
        tareas = _programador.listar()
        if not tareas:
            return "No hay ninguna tarea programada."
        lineas = []
        for t in tareas:
            estado = "activa" if t.activa else "pausada"
            veces = f", ejecutada {t.veces} veces" if t.veces else ""
            lineas.append(f"{t.id} · {t.nombre} — {t.descripcion()} ({estado}{veces})")
        return "Tareas programadas:\n" + "\n".join(lineas)

    id_tarea = (p.get("id") or "").strip()
    if not id_tarea:
        return "Hace falta el identificador de la tarea."

    if accion == "cancel":
        ok = _programador.cancelar(id_tarea)
        return "Tarea cancelada." if ok else f"No existe ninguna tarea con id {id_tarea}."

    if accion in ("pause", "resume"):
        activa = accion == "resume"
        ok = _programador.alternar(id_tarea, activa)
        if not ok:
            return f"No existe ninguna tarea con id {id_tarea}."
        return "Tarea reanudada." if activa else "Tarea pausada."

    return f"Acción no reconocida: {accion}."
