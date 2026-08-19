# -*- coding: utf-8 -*-
"""
Programador de tareas de JARVIS — cron, intervalo y una sola vez.

Adaptado de OpenJarvis (open-jarvis/OpenJarvis), Apache License 2.0.
Copyright The OpenJarvis Authors.
Consulta NOTICE.md para la atribución y la lista de cambios.

Diferencias respecto al original:
  - Traducido al español y encajado en el bucle de JARVIS.
  - Las tareas vencidas no llaman a un agente: entregan su texto a una función
    de despacho, que en JARVIS lo inyecta en la sesión Live igual que ya se
    hace con [PROACTIVE_CHECK] y [MONITOR_ALERT].
  - Analizador de cron propio, con los cinco campos y soporte de listas,
    rangos y pasos. El original solo miraba minuto y hora salvo que estuviera
    instalado `croniter`, así que ignoraba el día de la semana en la práctica.

Sin dependencias externas: sqlite3, threading y datetime de la biblioteca
estándar.
"""
from __future__ import annotations

import sqlite3
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable

BASE_DIR = Path(__file__).resolve().parent.parent
RUTA_BD = BASE_DIR / "memory" / "tareas.db"

TIPOS = ("cron", "intervalo", "una_vez")


# ─────────────────────────────── Cron ───────────────────────────────────────

def _campo_coincide(campo: str, valor: int, minimo: int, maximo: int) -> bool:
    """Evalúa un campo cron contra un valor. Admite `*`, `5`, `1,3`, `1-5`, `*/15`."""
    campo = campo.strip()
    if campo == "*":
        return True

    for trozo in campo.split(","):
        trozo = trozo.strip()
        if not trozo:
            continue

        paso = 1
        if "/" in trozo:
            trozo, _, texto_paso = trozo.partition("/")
            try:
                paso = int(texto_paso)
            except ValueError:
                continue
            if paso < 1:
                continue
            trozo = trozo.strip() or "*"

        if trozo == "*":
            desde, hasta = minimo, maximo
        elif "-" in trozo:
            a, _, b = trozo.partition("-")
            try:
                desde, hasta = int(a), int(b)
            except ValueError:
                continue
        else:
            try:
                desde = hasta = int(trozo)
            except ValueError:
                continue

        if desde > hasta or valor < desde or valor > hasta:
            continue
        if (valor - desde) % paso == 0:
            return True

    return False


def cron_coincide(expresion: str, momento: datetime) -> bool:
    """`minuto hora dia_mes mes dia_semana`. Domingo es 0.

    Devuelve False ante una expresión mal formada: una tarea que no salta nunca
    es mucho menos dañina que una que salta a deshora.
    """
    partes = (expresion or "").split()
    if len(partes) != 5:
        return False

    dia_semana = momento.weekday()          # lunes=0 … domingo=6
    dia_semana_cron = (dia_semana + 1) % 7  # domingo=0, como manda la costumbre

    return (
        _campo_coincide(partes[0], momento.minute,    0, 59)
        and _campo_coincide(partes[1], momento.hour,  0, 23)
        and _campo_coincide(partes[2], momento.day,   1, 31)
        and _campo_coincide(partes[3], momento.month, 1, 12)
        and _campo_coincide(partes[4], dia_semana_cron, 0, 6)
    )


def cron_valido(expresion: str) -> bool:
    partes = (expresion or "").split()
    if len(partes) != 5:
        return False
    # Se prueba contra un momento cualquiera: si revienta, no es válida
    try:
        cron_coincide(expresion, datetime.now())
    except Exception:
        return False
    return True


# ────────────────────────────── Tarea ───────────────────────────────────────

@dataclass
class TareaProgramada:
    texto: str                       # lo que se le dirá a JARVIS al vencer
    tipo: str                        # cron | intervalo | una_vez
    valor: str                       # expresión cron, segundos, o fecha ISO
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    nombre: str = ""
    activa: bool = True
    creada: str = ""
    ultima: str | None = None        # ISO de la última ejecución
    veces: int = 0

    def __post_init__(self):
        if not self.creada:
            self.creada = datetime.now().isoformat(timespec="seconds")
        if not self.nombre:
            self.nombre = self.texto[:40]

    def vencida(self, ahora: datetime) -> bool:
        if not self.activa:
            return False

        if self.tipo == "cron":
            if not cron_coincide(self.valor, ahora):
                return False
            # Un sondeo cada 30 s vería el mismo minuto dos veces
            return self._minuto(self.ultima) != ahora.strftime("%Y-%m-%dT%H:%M")

        if self.tipo == "intervalo":
            try:
                segundos = float(self.valor)
            except ValueError:
                return False
            if segundos <= 0:
                return False
            if self.ultima is None:
                return True
            try:
                return datetime.fromisoformat(self.ultima) + timedelta(seconds=segundos) <= ahora
            except ValueError:
                return True

        if self.tipo == "una_vez":
            if self.ultima is not None:
                return False
            try:
                return datetime.fromisoformat(self.valor) <= ahora
            except ValueError:
                return False

        return False

    @staticmethod
    def _minuto(iso: str | None) -> str:
        return (iso or "")[:16]

    def agotada(self) -> bool:
        """Una tarea de un solo disparo ya no sirve para nada."""
        return self.tipo == "una_vez" and self.ultima is not None

    def descripcion(self) -> str:
        if self.tipo == "cron":
            return f"cron «{self.valor}»"
        if self.tipo == "intervalo":
            seg = float(self.valor)
            if seg >= 3600:
                return f"cada {seg/3600:.0f} h"
            if seg >= 60:
                return f"cada {seg/60:.0f} min"
            return f"cada {seg:.0f} s"
        return f"el {self.valor.replace('T', ' a las ')}"


# ───────────────────────────── Almacén ──────────────────────────────────────

class AlmacenTareas:
    """Persistencia en SQLite. Sobrevive a reinicios de JARVIS."""

    def __init__(self, ruta: Path = RUTA_BD):
        self.ruta = Path(ruta)
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        self._crear()

    def _conectar(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.ruta, timeout=10)
        con.row_factory = sqlite3.Row
        return con

    def _crear(self) -> None:
        with self._conectar() as con:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS tareas (
                    id      TEXT PRIMARY KEY,
                    nombre  TEXT NOT NULL,
                    texto   TEXT NOT NULL,
                    tipo    TEXT NOT NULL,
                    valor   TEXT NOT NULL,
                    activa  INTEGER NOT NULL DEFAULT 1,
                    creada  TEXT NOT NULL,
                    ultima  TEXT,
                    veces   INTEGER NOT NULL DEFAULT 0
                )
                """
            )

    def guardar(self, t: TareaProgramada) -> None:
        with self._conectar() as con:
            con.execute(
                "INSERT OR REPLACE INTO tareas "
                "(id, nombre, texto, tipo, valor, activa, creada, ultima, veces) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (t.id, t.nombre, t.texto, t.tipo, t.valor,
                 1 if t.activa else 0, t.creada, t.ultima, t.veces),
            )

    def todas(self) -> list[TareaProgramada]:
        with self._conectar() as con:
            filas = con.execute("SELECT * FROM tareas ORDER BY creada").fetchall()
        return [
            TareaProgramada(
                id=f["id"], nombre=f["nombre"], texto=f["texto"], tipo=f["tipo"],
                valor=f["valor"], activa=bool(f["activa"]), creada=f["creada"],
                ultima=f["ultima"], veces=f["veces"],
            )
            for f in filas
        ]

    def borrar(self, id_tarea: str) -> bool:
        with self._conectar() as con:
            return con.execute(
                "DELETE FROM tareas WHERE id = ?", (id_tarea,)
            ).rowcount > 0


# ──────────────────────────── Programador ───────────────────────────────────

class Programador:
    """Hilo de fondo que vigila las tareas y las despacha al vencer."""

    def __init__(
        self,
        despachar: Callable[[TareaProgramada], None],
        registrar: Callable[[str], None] | None = None,
        almacen: AlmacenTareas | None = None,
        sondeo: int = 30,
    ):
        self._despachar = despachar
        self._registrar = registrar or (lambda _m: None)
        self._almacen = almacen or AlmacenTareas()
        self._sondeo = max(5, sondeo)
        self._parar = threading.Event()
        self._hilo: threading.Thread | None = None
        self._lock = threading.Lock()

    # ── ciclo de vida ───────────────────────────────────────────────────────

    def arrancar(self) -> None:
        if self._hilo and self._hilo.is_alive():
            return
        self._parar.clear()
        self._hilo = threading.Thread(target=self._bucle, daemon=True)
        self._hilo.start()

    def parar(self) -> None:
        self._parar.set()
        if self._hilo:
            self._hilo.join(timeout=self._sondeo + 2)

    def _bucle(self) -> None:
        while not self._parar.is_set():
            try:
                self._revisar()
            except Exception as e:
                self._registrar(f"ERR: Programador — {e}")
            self._parar.wait(timeout=self._sondeo)

    def _revisar(self) -> None:
        ahora = datetime.now()
        with self._lock:
            tareas = self._almacen.todas()

        for t in tareas:
            if not t.vencida(ahora):
                continue
            t.ultima = ahora.isoformat(timespec="seconds")
            t.veces += 1
            with self._lock:
                if t.agotada():
                    self._almacen.borrar(t.id)
                else:
                    self._almacen.guardar(t)
            try:
                self._despachar(t)
            except Exception as e:
                self._registrar(f"ERR: Tarea «{t.nombre}» — {e}")

    # ── gestión ─────────────────────────────────────────────────────────────

    def crear(self, texto: str, tipo: str, valor: str,
              nombre: str = "") -> TareaProgramada | str:
        """Crea una tarea. Devuelve la tarea, o un mensaje de error."""
        texto = (texto or "").strip()
        if not texto:
            return "La tarea necesita un texto que decirle a JARVIS."
        if tipo not in TIPOS:
            return f"Tipo no válido: {tipo}. Usa cron, intervalo o una_vez."

        if tipo == "cron" and not cron_valido(valor):
            return f"Expresión cron no válida: «{valor}». Formato: minuto hora dia mes dia_semana."
        if tipo == "intervalo":
            try:
                if float(valor) < 60:
                    return "El intervalo mínimo es de 60 segundos."
            except ValueError:
                return f"Intervalo no válido: «{valor}». Se esperan segundos."
        if tipo == "una_vez":
            try:
                if datetime.fromisoformat(valor) <= datetime.now():
                    return "Esa fecha ya pasó."
            except ValueError:
                return f"Fecha no válida: «{valor}». Formato ISO: 2026-08-20T09:00."

        t = TareaProgramada(texto=texto, tipo=tipo, valor=valor, nombre=nombre)
        with self._lock:
            self._almacen.guardar(t)
        return t

    def listar(self) -> list[TareaProgramada]:
        with self._lock:
            return self._almacen.todas()

    def cancelar(self, id_tarea: str) -> bool:
        with self._lock:
            return self._almacen.borrar(id_tarea)

    def alternar(self, id_tarea: str, activa: bool) -> bool:
        with self._lock:
            for t in self._almacen.todas():
                if t.id == id_tarea:
                    t.activa = activa
                    self._almacen.guardar(t)
                    return True
        return False
