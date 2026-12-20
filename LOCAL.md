# Actualización JARVIS 11.0 · 20 de diciembre de 2026

Rama de desarrollo: `development/jarvis-11`. Parte de JARVIS 10 (commit afc0d7a) y mantiene su perfil y directorio de instalación para no perder la configuración. Las ramas anteriores permanecen intactas.

- **Reactor Pro:** integración de la mejora visual local en Arc Core del HUD Qt: placa metálica en caché, iluminación, anillos dinámicos y reacción al audio disponible. No incorpora imágenes externas ni un servicio adicional. La paleta interna del reactor es azul/cian; el resto del HUD mantiene su color configurable.
- **Copiloto visual:** Herramientas → Documentos y visión → Copiloto visual. Selecciona un monitor, confirma una captura puntual y arrastra el rectángulo que quieras analizar. Solo el recorte confirmado llega a un modelo Ollama local con visión. No hay observación automática ni acciones sobre la pantalla.
- **Actualizaciones:** el centro de control de esta rama busca revisiones de JARVIS 11 y conserva su comprobación de integridad, pruebas y copias. Un centro de control 10 anterior no cambia de rama automáticamente; para pasar a 11 usa el nuevo paquete tras verificar CI.
- **Instalador:** la construcción de la revisión actual se publica como artefacto `JARVIS11-Windows` de la ejecución de GitHub Actions, tras construir el EXE. Utiliza solamente ejecuciones con las comprobaciones en verde. El archivo `entrega/JARVIS10-Setup.exe` versionado sigue siendo el instalador histórico de la base 10.
- Los módulos opcionales guardados en `extras/mark-lviii` pertenecen a otra variante y no se cargan ni se instalan con este cliente. No son funcionalidades integradas del HUD 11.

## Pruebas y estado

El resultado automatizado anterior (50252926465) fue correcto en Linux y Windows. La nueva revisión añade pruebas de geometría del recorte y render del reactor, además de volver a construir/verificar la instalación. Comprueba los resultados de esta revisión en Actions. Las pruebas físicas de cámara, micrófono, modelos de visión y percepción visual siguen pendientes.

---

# JARVIS 10.0 · Edición local de prueba

Esta rama parte de la edición 9.0 del commit eb98b89. Mantiene el código y créditos de Shadelight y FatihMakes. Mark LVIII sirvió como referencia funcional. Uso no comercial CC BY-NC 4.0. El número de VERSION corresponde al proyecto de origen.

## Instalación en Windows de 64 bits

1. Cierra el HUD y el centro de control. Abre entrega/JARVIS10-Setup.exe. El instalador NSIS carece de firma Authenticode. Respeta las restricciones de Windows, del antivirus y del administrador. No instales si el origen o la huella no coinciden con la publicación.
2. Elige instalar para tu usuario. Si falta Python 3.11 o 3.12 x64 con Tk, puedes autorizar WinGet. El programa queda en %LOCALAPPDATA%\Programs\JarvisShadelight10. No reemplaza una instalación de 9.0.
3. En el asistente final pulsa **Instalar / reparar dependencias**. Se descargan paquetes Python en .venv-local. Whisper es opcional. Para el motor puedes pulsar **Preparar IA local · Ollama y Qwen 3B** si tienes varios GB libres. También puedes conservar modelos locales existentes. Requiere Internet para la preparación. El reconocimiento puede descargar su modelo la primera vez.
4. Abre **JARVIS 10** en el escritorio y elige el modelo instalado. Prueba primero por texto. El acceso a notas, micrófono, cámara, investigación y móvil requiere controles separados. No uses la entrada antigua main.py para esta edición local.
5. Para reparar archivos vuelve a abrir el EXE. Para reparar dependencias usa el centro de control. Desinstala desde Aplicaciones instaladas de Windows. Se conservan el entorno, los datos de %LOCALAPPDATA%\JarvisShadelight10, registros y copias. No hay migración automática desde 9.0.

## Cambios de 10.0

- Selección automática opcional por turno de texto según tarea y RAM. El selector exige tamaños reconocibles en el nombre del modelo. Si no encuentra candidato, elige manualmente. El reintento solo se permite antes de mostrar texto.
- El modo de interrupción con Piper compara la señal capturada con la salida reciente. La articulación estimada del avatar se detiene durante silencios. No equivale a alineación fonética. Usa auriculares para las primeras pruebas.
- Prueba «sube el volumen», «minimiza VS Code» o «recuérdame de lunes a viernes a las 10:15 estudiar». Revisa siempre la confirmación. Desde la búsqueda gráfica puedes elegir Google, GitHub o Wikipedia.
- Guarda una nota como «Preferencia idioma: español». Con el uso de notas habilitado se incorporan hasta cuatro claves recientes. Una nueva nota «Corrección idioma: italiano» sustituye esa clave en el contexto. Puedes editar o borrar ambas.
- La captura permite elegir una mitad de la pantalla antes de previsualizar y confirmar. Los modos JSON se revisan con una huella de su contenido normalizado. La huella no acredita autoría.
- El panel móvil HTTPS muestra estado, pausa consultas en segundo plano y permite cerrar la sesión. Usa una red privada y un certificado de confianza para la IP. Cada solicitud de texto necesita aprobación en el PC. No se reenvía sola tras un corte.
- Los permisos se conservan. No se incluyen extensiones ejecutables. Consulta PROGRESO.md en la rama para ver las pruebas pendientes.

## Historial de la base 9.0

Adaptación personal no comercial de Shadelight JARVIS MARK IX, derivado de FatihMakes. Se mantienen los créditos y las condiciones CC BY-NC 4.0 de LICENSE y NOTICE.md. La rama main original no se modifica.

## Actualización de una instalación existente
Desde el centro de control pulsa Buscar actualizaciones con el HUD cerrado. No reinstala las dependencias existentes. Verifica los hashes de los archivos, compila los fuentes descargados, crea copias y restaura ante errores durante la sustitución. La versión nueva añade pruebas unitarias previas a futuras aplicaciones de cambios. El primer salto desde un actualizador anterior no ejecuta todavía ese paso.

## Funciones conectadas en el nuevo HUD
- Ollama local, listado de modelos instalados, respuestas de texto progresivas y cancelación cooperativa.
- Conversación por turnos de duración variable; Whisper local, selector de micrófono, voz Windows y salida SAPI seleccionable. Micrófono cerrado durante síntesis y generación. No es conversación dúplex.
- Modo Esperar JARVIS bajo consentimiento; reconocimiento de palabra mediante Whisper, saludo y apertura a pantalla completa. No se promete latencia inferior a un segundo.
- Voz neuronal Piper opcional: Herramientas > Preparar voz Piper. La instalación y la descarga de la voz española requieren autorización e Internet una sola vez; marcar Piper local tras prepararla. Usa la salida predeterminada del sistema. SAPI queda como respaldo.
- Notas explícitas guardadas localmente mediante DPAPI de Windows y SQLite, visibles y eliminables; opción Usar notas para incorporar contexto. No se guardan automáticamente todas las conversaciones.
- Recordatorios persistentes de una sola vez y avisos mientras el HUD está abierto; recuperación de vencidos al volver a abrir. No ejecutan órdenes.
- Consulta explícita de referencias públicas en Wikipedia y elaboración de informes locales. Solo se envía la consulta pública, no las notas ni el historial.
- Lectura de archivos de texto seleccionados, análisis de imágenes y pantalla con un modelo Ollama que declare visión. Captura de cámara bajo consentimiento y vista previa; OpenCV opcional.
- Estado de CPU/RAM/disco y apertura explícita de Calculadora, Bloc de notas o Explorador. No hay acceso autónomo general al sistema.
- Reactor 3D original inspirado en MARK 58; conserva HUD y bandeja de Shadelight.
- Inicio opcional del centro de control con Windows, sin activar micrófono automáticamente.

## Mejoras 8.1
- Rutinas recurrentes por intervalo, edición/búsqueda de notas, informes cifrados y extracción de PDF (pypdf opcional) y Word DOCX.
- Memoria vectorial opcional con un modelo de embeddings local ya instalado; caché cifrada y eliminación al editar notas.
- Cola de investigación con autorización de red por sesión, checkpoints y recuperación al volver a abrir. No ejecuta acciones de escritorio.
- Selector de modelos con estimación conservadora de RAM y modo ligero, avatar sintético opcional con movimiento bucal por amplitud de Piper (no sincronización fonética completa).
- Permisos visibles por sesión; copias de archivos explícitas sin sobrescritura, comprobación SHA-256 y deshacer solo copias intactas; buscador en navegador predeterminado.
- Modos especializados y extensiones declarativas JSON revisadas por el usuario. Formato: {"name":"Historia","instruction":"Explica los hechos en orden cronológico."}. No son plugins ejecutables.
- Instancia única del HUD y pruebas CI de sintaxis/núcleo, con comprobación Windows offscreen añadida.

## Mejoras 8.2
- Preferencias locales persistentes (modelo, idioma, audio, avatar, modo ligero); no conservan permisos de micrófono, cámara ni red.
- Activación ligera opcional OpenWakeWord, frase preentrenada Hey JARVIS. Si falta, se usa Whisper para reconocer JARVIS. Preparación con permiso, desde Herramientas. Modo espera minimizado visible, regreso opcional al despedirse, atajo Ctrl+Shift+Espacio y cierre de escucha al cerrar la ventana.
- Síntesis Piper por frases cortas; interrupción hablada experimental con auriculares durante conversación continua. No es dúplex completo ni cancelación de eco avanzada; tras interrumpir, repite la petición.
- Órdenes directas de usuario por voz/texto para notas, recordatorios, noticias y tres aplicaciones de Windows; confirmación humana independiente del modelo. Las consultas de hora, fecha y estado del equipo no dependen de la IA.
- Titulares públicos de Google News RSS e investigación combinada con Wikipedia; solo se envía la consulta y se distinguen titulares de artículos completos.
- Compañero móvil HTTPS experimental, sesión de 15 minutos, clave aleatoria y aprobación en el PC por mensaje. No permite cámara, archivos, acciones ni memoria del PC. Necesita certificado confiable que coincida con la interfaz privada seleccionada; no abre puertos del router ni modifica el firewall. No funciona con el PC apagado.
- Centro de control con acceso directo opcional y comprobación de CI pública antes de aplicar nuevas versiones; el actualizador anterior no tenía esta condición.
- Corrección de cierre de hilos Qt; pruebas de arranque Windows sin pantalla física.

## Integración MARK 58 (8.3)
Inspirada en los contratos de `providers/base.py`, `providers/engine_pipeline.py`, `actions/window_control.py`, `core/routines/engine.py`, `core/viseme.py` y `gui/reactor.py` de [FatihMakes MARK LVIII](https://github.com/FatihMakes/Mark-LVIII/tree/87ae1c6c50acbbee19020fe646b0f04512a70635), CC BY-NC 4.0. Son implementaciones adaptadas al HUD existente, no una copia literal ni una integración completa de MARK 58.
- Proveedores locales: Ollama y APIs compatibles de LM Studio (1234), llama.cpp (8080) y vLLM (8000); servidor previamente instalado y escuchando en loopback. La visión y embeddings siguen ligados a Ollama. Prueba de motor separada.
- Filtrado de bloques de razonamiento, historial limitado por tamaño y voz por frases en paralelo con la generación. La interrupción hablada sigue siendo experimental por turnos; desactiva la voz progresiva al usarla.
- Arc Core con indicadores CPU/RAM, anillos y lectura real de amplitud del micrófono/Piper; avatar con parpadeo, cejas y estimación de formas bucales a partir de letras y tiempo de audio. No es alineación fonética precisa.
- Control de ventanas visibles de Windows (foco, minimizar, maximizar, restaurar) con selección y confirmación, identidad verificada y comprobación del resultado; no ejecuta órdenes arbitrarias.
- Investigación por fases con extractos acotados de Wikipedia, verificación literal de citas en código y referencias; la interpretación semántica no queda certificada. La cola usa una conversación aislada, sin recuerdos privados.
- Recordatorios semanales con días y hora local. Se entregan mientras el HUD está en ejecución; no se instala un servicio nuevo.

## Integración MARK 58 (8.4)
- Archivo de conversaciones por consentimiento: buffer de hasta 20 turnos de texto directo, guardado manual cifrado, visualización y eliminación. No se archivan automáticamente imágenes ni órdenes, ni se restaura contexto sin una petición posterior.
- Agentes de texto General, Estudio, Programación y Redacción con tres fases (plan, desarrollo, revisión), checkpoints cifrados, reanudación explícita, cancelación y eliminación. Sin herramientas externas ni ejecución de código.
- Rutinas mensuales (último día si el mes es corto), horario de silencio que pospone avisos y resumen local opcional al abrir.
- Control de volumen propio y salida de Piper independiente de SAPI; filtro experimental de similitud espectral de eco con Piper durante interrupción por voz. No es cancelación acústica ni sustituye auriculares. No conserva audio.
- Los permisos siguen siendo explícitos; el funcionamiento con hardware debe probarse en el equipo.

## Integración MARK 58 (8.5)
- Recuperación explícita de contexto de conversación guardada: reemplaza el historial activo por hasta cuatro turnos recientes dentro del presupuesto de contexto. No recupera adjuntos.
- Distribución de ventanas en mitades y cuartos del monitor actual, mediante selección visible y verificación de identidad y geometría. No cierra aplicaciones ni fuerza cambios sobre ventanas protegidas.
- Personalización del color del HUD mediante la paleta existente de Shadelight y objetivo de FPS configurable; el modo ligero conserva su límite.
- Informe de CPU, RAM, GPU, VRAM y temperatura con indicación de sensores no disponibles.
- Menú de herramientas organizado por ocho categorías; se conservan todas las acciones previas.

## Integración MARK 58 (8.6)
- Catálogo de órdenes por texto o voz: modos, agente de texto, búsquedas, investigación con citas, biblioteca de cinco aplicaciones de Windows, ventanas por nombre en procesos concretos y controles multimedia. Las acciones conservan confirmación individual; no se ejecutan comandos ni salidas del modelo.
- Ayuda de órdenes y estado del equipo disponibles sin inferencia. Las ventanas se identifican por nombre de proceso y se vuelven a verificar; si hay más de una coincidencia, se pide selección manual.
- Búsquedas públicas explícitas aisladas de historial y notas. Noticias y extractos se presentan directamente, y la investigación por fases conserva las citas comprobadas. Se refuerza el tratamiento de los datos como referencias no confiables y la identificación de entidades en el prompt.
- Multimedia mediante cuatro teclas estándar del sistema; no se comprueba la reproducción ni se modifica el volumen de aplicaciones. No se simula éxito.
- No se añaden dependencias ni se cambia el modelo elegido.

## Integración MARK 58 (8.7)
- Selector de voces SAPI instaladas, ritmo de voz y sensibilidad del micrófono; opciones persistentes locales, sin persistir autorización del micrófono.
- Interrupción hablada experimental: después de detectar una nueva intervención en conversación continua y con permiso explícito, detiene la respuesta e intenta conservar en memoria temporal el comienzo y el resto de la frase hasta detectar silencio (máximo ocho segundos). El siguiente turno usa la frase capturada. No archiva audio. Sigue sin ser dúplex completo ni cancelación de eco avanzada; necesita auriculares y pruebas con micrófono real.

## Integración MARK 58 (8.8)
- Peticiones directas en lenguaje más natural (saludo JARVIS, fórmulas de cortesía y preguntas explícitas de apertura, ventana, búsqueda y modos). Todavía no es un selector general basado en modelo.
- Creación por voz o texto de rutinas semanales y mensuales; siguen requiriendo confirmación, y avisos mientras el HUD está abierto.
- Ejecución directa de agentes locales por petición autorizada; nuevo perfil Equipo con coordinador, especialista y revisor en tres llamadas aisladas al modelo seleccionado. Reutiliza checkpoints cifrados y admite interrupción y continuación. Son tres roles de texto secuenciales, no agentes autónomos con acceso al PC.

## Integración MARK 58 (8.9)
- Cinco nuevos estilos originales del HUD, con color, reactor/Arc Core/avatar y nivel de animación; preservan personalización manual.
- Diagnóstico de los cuatro motores locales en loopback y candidatos según RAM disponible (estimaciones conservadoras, no mediciones reales de rendimiento). No cambia ni instala modelos.
- Visión de pantalla con elección de monitor, captura individual autorizada, previsualización, confirmación y reducción de tamaño antes de inferencia. No hay vigilancia continua ni grabación.
- Ordenación de referencias por título exacto y el ranking de la API; las coincidencias dudosas siguen requiriendo revisión.

## Integración MARK 58 (9.0)
- Selector inteligente local: cuando una petición directa en español no coincide con las órdenes deterministas, y empieza con una fórmula explícita de solicitud, el modelo puede proponer una herramienta de un catálogo restringido.
- La propuesta JSON pasa por validación estricta de campos, operaciones, aplicaciones y consultas; las consultas públicas deben ser fragmentos textuales del mensaje original. Nunca se autoriza una acción desde una salida de modelo. Se muestra la petición original y la propuesta al usuario para confirmación individual. No se incluyen comandos de terminal, acciones administrativas, notas ni recordatorios en el catálogo del modelo.
- La selección inteligente puede desactivarse desde Herramientas, y no está activa en modo ligero. El clasificador usa una conversación aislada, sin notas, contexto anterior, imágenes ni herramientas.
- La tasa de selección del modelo no está medida sobre peticiones reales; las pruebas cubren el validador con respuestas simuladas, no garantizan la precisión de un modelo instalado.

## Validación
Las comprobaciones de GitHub Actions cubren sintaxis, lógica del núcleo, arranque y cierre del HUD offscreen y DPAPI en Windows. Las pruebas de modelo usan respuestas simuladas. El historial de resultados está en la pestaña Actions del repositorio. La edición sigue siendo una preview: no se han probado SAPI, Piper, Whisper, cámara, Ollama real ni hardware del usuario.

## Pendiente
Pipeline completo de MARK 58, dúplex y cancelación de eco avanzada, agentes multipropósito con planificación, plugins ejecutables auditados, llamada móvil y conexión HTTPS probada en el dispositivo, control de aplicaciones más amplio, sincronización labial fonética y visión continua, instalador EXE y verificación integral en Windows. El PC apagado no puede ejecutar inferencia local. No se requiere suscripción ni API de pago; puede haber consumo eléctrico, hardware y descargas.
