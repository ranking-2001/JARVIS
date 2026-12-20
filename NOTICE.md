# NOTICE

## Proyecto original

Este software es una **obra derivada** de:

**Mark L** — asistente personal de IA
Autor: **FatihMakes**
Repositorio: https://github.com/FatihMakes/Mark-L
Canal: https://www.youtube.com/@FatihMakes

Licencia declarada por el autor original en su `readme.md`:

> Personal and non-commercial use only.
> Licensed under Creative Commons BY-NC 4.0.
> https://creativecommons.org/licenses/by-nc/4.0/

El repositorio original no incluye un fichero `LICENSE` formal; la declaración
anterior es la única constancia de licencia publicada por su autor y se
reproduce aquí literalmente.

## Cambios realizados en esta edición

Conforme al requisito de la licencia de **indicar las modificaciones**, esta
versión difiere del original en:

- Traducción íntegra al español: personalidad del asistente, interfaz gráfica,
  panel remoto, mensajes de registro, voces de síntesis y reconocimiento, y
  región de las búsquedas web.
- Integración de escritorio: icono de aplicación e identidad propia en la barra
  de tareas, bandeja del sistema con menú, y cierre a bandeja.
- Atajos de teclado globales, reasignables desde la interfaz, con detección de
  conflictos y migración del formato de configuración anterior.
- Dictado global por voz con transcripción local, pegado en la ventana activa y
  restauración del portapapeles.
- JARVIS Mini: ventana flotante de consulta rápida.
- Gestión de la clave API desde la interfaz e interruptor para pausar la
  conexión con el proveedor de IA.
- Fuente única de versión y nomenclatura de generaciones.
- Batería de pruebas automatizadas.

Ficheros añadidos en esta edición y no presentes en el original:
`core/version.py`, `core/tray.py`, `core/hotkeys.py`, `core/dictation.py`,
`VERSION`, `NOTICE.md`, `CHANGELOG.md`, `LICENSE`, `test_*.py`.

## Código de terceros

### OpenJarvis

El programador de tareas (`core/scheduler.py`) está adaptado de:

**OpenJarvis** — https://github.com/open-jarvis/OpenJarvis
Copyright The OpenJarvis Authors
Licencia: Apache License 2.0 — https://www.apache.org/licenses/LICENSE-2.0

Conforme al apartado 4(b) de la licencia Apache 2.0, se indican los cambios:

- Traducido al español y encajado en el bucle de eventos de JARVIS.
- Las tareas vencidas no invocan a un agente: entregan su texto a una función
  de despacho que lo inyecta en la sesión Live, como ya se hacía con
  `[PROACTIVE_CHECK]` y `[MONITOR_ALERT]`.
- Analizador de expresiones cron propio, con los cinco campos y soporte de
  listas, rangos y pasos. El original solo interpretaba minuto y hora salvo que
  estuviera instalado `croniter`, de modo que ignoraba el día de la semana.
- Esquema de base de datos y API reescritos en español.
- Añadida validación al crear tareas y batería de pruebas propia.

## Atribución

```
Proyecto original
FatihMakes — https://github.com/FatihMakes/Mark-L

Traducción, rediseño y desarrollo adicional
Alberth — 2026
```

## Marvel

«J.A.R.V.I.S.», «Iron Man», «Mark» y los nombres de las armaduras son marcas y
propiedad de Marvel Characters, Inc. Este proyecto no está afiliado a Marvel ni
a The Walt Disney Company, ni cuenta con su respaldo. Las referencias son un
homenaje sin ánimo comercial, y no se distribuye ningún material gráfico,
sonoro ni audiovisual propiedad de Marvel.

## Actualización local 11

Reactor Pro original, selector de recorte y adaptación de la interfaz desarrollados para este proyecto; se mantienen las atribuciones y condiciones anteriores. Los extras experimentales son extensiones de otra variante, no recursos oficiales de Marvel.
