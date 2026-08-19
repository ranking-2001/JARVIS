# Registro de cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).
Versionado según [SemVer](https://semver.org/lang/es/).

Las generaciones **MARK** son un homenaje a las armaduras de Iron Man y marcan
saltos grandes de capacidad. No son nomenclatura canónica de Marvel: en el MCU
los números Mark pertenecen a los trajes, no a JARVIS.

---

## [1.2.0] — MARK IX · AUTOMATION — 2026-08-19

### Añadido

- **Tareas recurrentes** que JARVIS ejecuta por sí mismo, con tres tipos:
  `cron` de cinco campos, `intervalo` en segundos y `una_vez` con fecha ISO.
  Se crean, listan, pausan y cancelan por voz.
- Persistencia en SQLite: las tareas sobreviven a los reinicios.
- Al vencer, el texto de la tarea se inyecta en la sesión Live con la etiqueta
  `[TAREA_PROGRAMADA]`, el mismo mecanismo que ya usaban `[PROACTIVE_CHECK]` y
  `[MONITOR_ALERT]`. Eso permite que la tarea *haga* algo, no solo que avise.
- Analizador de cron propio con soporte de listas (`8,14,20`), rangos (`1-5`)
  y pasos (`*/15`) en los cinco campos.

### Procedencia

`core/scheduler.py` está adaptado de [OpenJarvis](https://github.com/open-jarvis/OpenJarvis),
Apache License 2.0. El original resolvía cron con `croniter` y, sin esa
dependencia, solo miraba minuto y hora — ignoraba el día de la semana, así que
«los lunes a las ocho» habría saltado todos los días. Esta versión analiza los
cinco campos sin dependencias externas. Consulta [NOTICE.md](NOTICE.md).

### Seguridad

- Una expresión cron mal formada nunca dispara. Saltar a deshora es peor que no
  saltar.
- Intervalo mínimo de 60 segundos, para que un error de dictado no genere una
  tarea que se ejecute cada segundo.

---

## [1.1.0] — MARK VIII · WORKSPACE — 2026-08-19

### Añadido

- **Panel de conversación** separado del registro técnico. Lo hablado se
  muestra en tipografía de lectura, con el hablante y la hora diferenciados;
  el registro se queda con la traza de máquina — `SYS`, `ERR`, herramientas.
- Al primer mensaje el orbe cede sitio y el centro pasa a ser el espacio de
  trabajo, en vez de un radar decorativo ocupando media pantalla.
- **VRAM** en el monitor del sistema, leída por NVML reaprovechando la DLL que
  ya se cargaba para el uso de GPU. Es el límite que de verdad frena cuando se
  ejecutan modelos en local, más informativo que el porcentaje de uso.
- Botón para limpiar la conversación.

### Cambiado

- El reparto ocurre dentro de `write_log()`, así que ni `main.py` ni los veinte
  módulos de acciones necesitaron cambio alguno.
- «REGISTRO DE ACTIVIDAD» pasa a llamarse «REGISTRO TÉCNICO», que es lo que es.

### Corregido

- Las etiquetas de hablante aparecían pegadas al final del mensaje anterior:
  `insertHtml()` fusiona los `<div>` con el bloque previo. El documento se
  repinta entero en cada mensaje.

---

## [1.0.0] — MARK VII · AUTONOMOUS — 2026-08-19

Primera versión pública.

### Añadido

- **JARVIS Mini**: ventana flotante tipo Spotlight (`Ctrl+Alt+Space`) para
  consultar sin abrir la interfaz completa. Acepta texto o voz, muestra la
  respuesta en línea y se arrastra por la pantalla.
- Botón de micrófono del Mini con grabación manual: primer clic abre, segundo
  cierra. El texto va al campo del Mini, no al portapapeles.
- `VERSION` como fuente única de versión, leída por la interfaz.
- `core/version.py` con las generaciones MARK.

### Corregido

- El registro etiquetaba los mensajes del usuario buscando el prefijo `you:`,
  que dejó de existir al traducir la interfaz a `Tú:`. Las frases propias
  salían con el color de mensaje de sistema.
- El Mini conservaba el alto de la respuesta anterior al reabrirse: ocultar el
  área de respuesta no encoge la ventana por sí solo, porque el layout mantiene
  su mínimo hasta reactivarse y el `resize` quedaba recortado.
- Las tres apariciones de `MARK XLIX` cableadas en la interfaz.

---

## [0.9.5] — MARK VI · DICTATION

### Añadido

- **Dictado global** con `Ctrl+Shift+Space`: mantener pulsado, hablar, soltar.
  El texto aparece donde estuviera el cursor, en cualquier aplicación.
- Push-to-talk real mediante `GetAsyncKeyState`, consultado solo mientras se
  graba. `RegisterHotKey` no informa de la soltada de teclas, y un hook de
  teclado de bajo nivel habría interceptado todas las pulsaciones del sistema.
- Pegado por portapapeles más `Ctrl+V`, con restauración del contenido
  anterior. Se recupera el foco de la ventana destino antes de pegar.
- Tres estilos de transcripción: `literal`, `limpio` y `profesional`.
- Tres destinos: pegar, revisar en ventana editable, o solo copiar.
- Transcripción local con Whisper, carga diferida en segundo plano.

### Seguridad

- El registro guarda un extracto de 60 caracteres del dictado, nunca completo.

---

## [0.9.0] — MARK V · SHORTCUTS

### Añadido

- Panel **Configuración → Atajos de teclado**, con captura de combinación en
  vivo, activación individual y restauración de valores predeterminados.
- Detección de conflictos entre atajos, normalizando el orden de los
  modificadores para que `Alt+Ctrl+J` y `Ctrl+Alt+J` se reconozcan iguales.
- Detección de combinaciones ya ocupadas por Windows, informando de cuál falló.
- Aplicación en caliente: los cambios no requieren reiniciar.

### Cambiado

- Las claves planas `hotkey_mute`, `hotkey_window` y `hotkey_dictation` migran
  automáticamente a una sección única `hotkeys` y se eliminan del JSON.

### Seguridad

- Se rechazan las teclas sueltas sin modificador: registrarlas globalmente las
  inutilizaría en todas las aplicaciones del sistema.
- `Ctrl+Space` para «Hablar con JARVIS» viene desactivado de fábrica, por su
  choque con el conmutador de idioma de Windows y con el autocompletado de los
  editores.

---

## [0.8.0] — MARK IV · DESKTOP

### Añadido

- **Bandeja del sistema**: la `X` esconde en lugar de cerrar, con aviso la
  primera vez. Menú con abrir, silenciar micrófono, configuración, atajos y
  salir completamente.
- Atajos globales `Ctrl+Alt+M` y `Ctrl+Alt+J` mediante `RegisterHotKey` de
  `user32` con `ctypes`, sin dependencias nuevas ni permisos de administrador.
- Icono de aplicación en ventana y barra de tareas, con identidad propia de
  Windows para no agruparse bajo `python.exe`.

### Corregido

- El icono existía y era válido, pero solo se usaba para el acceso directo del
  escritorio: nunca se aplicaba a la ventana.

---

## [0.7.0] — MARK III · TRANSLATION

### Añadido

- Configuración de la clave API de Gemini desde la interfaz, con mostrar y
  ocultar. Antes solo se podía escribir en el asistente de primer arranque.
- Interruptor para pausar la conexión con Gemini sin borrar la clave, releído
  en cada intento de conexión.

### Cambiado

- Traducción íntegra al español: personalidad del asistente, interfaz gráfica,
  panel remoto del móvil, mensajes de registro y del instalador.
- Voces por defecto a español: `es-ES-AlvaroNeural` en EdgeTTS, `ef_dora` en
  Kokoro, y `es` en Whisper y Vosk.
- Búsquedas web con región `es-es`.
- Estados del HUD mostrados en español, conservando los identificadores
  internos en inglés porque el motor los compara por igualdad.

### Corregido

- El mapa de idiomas de Kokoro declaraba `e` como alemán cuando corresponde a
  español, e incluía un código `s` inexistente.
- Restos de texto en turco en mensajes visibles.

---

## [0.5.0] — MARK II · INTEGRATION

Base heredada del proyecto original **Mark L** de FatihMakes: sesión de voz en
tiempo real con la API Live de Gemini, HUD en PyQt6, memoria persistente,
visión de pantalla y webcam, panel remoto para móvil y veinte módulos de
herramientas.

Consulta [NOTICE.md](NOTICE.md) para la atribución completa.

---

## [0.1.0] — MARK I · PROTOTYPE

Prototipo original del autor del proyecto base.
