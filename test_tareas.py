# -*- coding: utf-8 -*-
"""Comprobaciones del programador de tareas.

    python test_tareas.py
"""
import tempfile
from datetime import datetime, timedelta
from pathlib import Path


def test_cron_campos_basicos():
    from core.scheduler import cron_coincide

    # miércoles 20 de agosto de 2026, 09:00
    m = datetime(2026, 8, 19, 9, 0)
    assert m.weekday() == 2, "el caso de prueba asume miércoles"

    assert cron_coincide("0 9 * * *", m), "todos los días a las 9:00"
    assert not cron_coincide("0 10 * * *", m)
    assert not cron_coincide("1 9 * * *", m)
    assert cron_coincide("* * * * *", m), "cada minuto"
    assert cron_coincide("0 9 19 8 *", m), "día y mes exactos"
    assert not cron_coincide("0 9 20 8 *", m)


def test_cron_dia_de_la_semana():
    """Domingo es 0. El original ignoraba este campo salvo con croniter."""
    from core.scheduler import cron_coincide

    domingo   = datetime(2026, 8, 23, 9, 0)
    lunes     = datetime(2026, 8, 24, 9, 0)
    miercoles = datetime(2026, 8, 19, 9, 0)

    assert domingo.weekday() == 6 and lunes.weekday() == 0

    assert cron_coincide("0 9 * * 0", domingo), "0 debe ser domingo"
    assert not cron_coincide("0 9 * * 0", lunes)
    assert cron_coincide("0 9 * * 1", lunes), "1 debe ser lunes"
    assert cron_coincide("0 9 * * 3", miercoles), "3 debe ser miércoles"
    assert cron_coincide("0 9 * * 1-5", lunes), "rango entre semana"
    assert not cron_coincide("0 9 * * 1-5", domingo)


def test_cron_listas_y_pasos():
    from core.scheduler import cron_coincide

    base = datetime(2026, 8, 19, 0, 0)
    assert cron_coincide("*/15 * * * *", base.replace(minute=0))
    assert cron_coincide("*/15 * * * *", base.replace(minute=30))
    assert not cron_coincide("*/15 * * * *", base.replace(minute=31))
    assert cron_coincide("0 8,14,20 * * *", base.replace(hour=14))
    assert not cron_coincide("0 8,14,20 * * *", base.replace(hour=15))


def test_cron_invalido_no_dispara():
    """Ante una expresión rota, nunca disparar. Saltar a deshora es peor."""
    from core.scheduler import cron_coincide, cron_valido

    m = datetime(2026, 8, 19, 9, 0)
    for malo in ("", "0 9", "loquesea", "0 9 * *", "0 9 * * * *"):
        assert not cron_coincide(malo, m), f"«{malo}» no debe disparar"
        assert not cron_valido(malo)
    assert cron_valido("0 9 * * 1-5")


def test_vencimiento_por_intervalo():
    from core.scheduler import TareaProgramada

    ahora = datetime(2026, 8, 19, 12, 0)
    t = TareaProgramada(texto="estira", tipo="intervalo", valor="3600")

    assert t.vencida(ahora), "sin ejecuciones previas debe vencer ya"

    t.ultima = ahora.isoformat()
    assert not t.vencida(ahora + timedelta(minutes=59))
    assert t.vencida(ahora + timedelta(minutes=60))

    t.activa = False
    assert not t.vencida(ahora + timedelta(hours=5)), "pausada no debe vencer"


def test_una_vez_solo_dispara_una_vez():
    from core.scheduler import TareaProgramada

    ahora = datetime(2026, 8, 19, 12, 0)
    t = TareaProgramada(
        texto="llama al fontanero", tipo="una_vez",
        valor=(ahora - timedelta(minutes=1)).isoformat(),
    )
    assert t.vencida(ahora)
    t.ultima = ahora.isoformat()
    assert not t.vencida(ahora + timedelta(days=1))
    assert t.agotada(), "debe poder borrarse tras ejecutarse"


def test_cron_no_repite_en_el_mismo_minuto():
    """El sondeo va cada 30 s: el mismo minuto se ve dos veces."""
    from core.scheduler import TareaProgramada

    m = datetime(2026, 8, 19, 9, 0, 0)
    t = TareaProgramada(texto="el tiempo", tipo="cron", valor="0 9 * * *")

    assert t.vencida(m)
    t.ultima = m.isoformat(timespec="seconds")
    assert not t.vencida(m.replace(second=30)), "no debe repetir en el mismo minuto"
    assert t.vencida(m + timedelta(days=1)), "al día siguiente sí"


def test_almacen_persiste():
    from core.scheduler import AlmacenTareas, TareaProgramada

    ruta = Path(tempfile.mkdtemp()) / "tareas.db"
    a = AlmacenTareas(ruta)
    t = TareaProgramada(texto="dame las noticias", tipo="cron", valor="0 8 * * 1-5")
    a.guardar(t)

    otro = AlmacenTareas(ruta)          # como si JARVIS se hubiera reiniciado
    guardadas = otro.todas()
    assert len(guardadas) == 1
    assert guardadas[0].texto == "dame las noticias"
    assert guardadas[0].valor == "0 8 * * 1-5"

    assert otro.borrar(t.id)
    assert otro.todas() == []
    assert not otro.borrar(t.id), "borrar dos veces debe devolver False"


def test_validacion_al_crear():
    from core.scheduler import AlmacenTareas, Programador

    ruta = Path(tempfile.mkdtemp()) / "tareas.db"
    p = Programador(despachar=lambda t: None, almacen=AlmacenTareas(ruta))

    assert isinstance(p.crear("", "cron", "0 9 * * *"), str), "texto vacío"
    assert isinstance(p.crear("x", "loquesea", "1"), str), "tipo inválido"
    assert isinstance(p.crear("x", "cron", "roto"), str), "cron inválido"
    assert isinstance(p.crear("x", "intervalo", "30"), str), "intervalo por debajo del mínimo"
    assert isinstance(p.crear("x", "intervalo", "abc"), str)
    assert isinstance(p.crear("x", "una_vez", "2020-01-01T00:00"), str), "fecha pasada"

    ok = p.crear("dame el tiempo", "cron", "0 9 * * *", nombre="tiempo")
    assert not isinstance(ok, str), ok
    assert p.listar()[0].nombre == "tiempo"


def test_despacho_y_borrado_de_una_vez():
    from core.scheduler import AlmacenTareas, Programador, TareaProgramada

    ruta = Path(tempfile.mkdtemp()) / "tareas.db"
    almacen = AlmacenTareas(ruta)
    disparadas = []
    p = Programador(despachar=disparadas.append, almacen=almacen)

    vencida = TareaProgramada(
        texto="ya toca", tipo="una_vez",
        valor=(datetime.now() - timedelta(minutes=1)).isoformat(),
    )
    futura = TareaProgramada(
        texto="aún no", tipo="una_vez",
        valor=(datetime.now() + timedelta(days=1)).isoformat(),
    )
    almacen.guardar(vencida)
    almacen.guardar(futura)

    p._revisar()

    assert [t.texto for t in disparadas] == ["ya toca"], "solo la vencida"
    restantes = [t.texto for t in almacen.todas()]
    assert restantes == ["aún no"], "la de un solo disparo debe borrarse sola"


def test_pausar_y_reanudar():
    from core.scheduler import AlmacenTareas, Programador

    ruta = Path(tempfile.mkdtemp()) / "tareas.db"
    p = Programador(despachar=lambda t: None, almacen=AlmacenTareas(ruta))
    t = p.crear("dame el tiempo", "cron", "0 9 * * *")

    assert p.alternar(t.id, False)
    assert p.listar()[0].activa is False
    assert p.alternar(t.id, True)
    assert p.listar()[0].activa is True
    assert not p.alternar("noexiste", False)


if __name__ == "__main__":
    for nombre, fn in sorted(list(globals().items())):
        if nombre.startswith("test_"):
            fn()
    print("OK — comprobaciones del programador pasadas")
