# JARVIS 8.0 — edición local de Shadelight (preview)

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

## Validación
21 pruebas unitarias y compilación de fuentes pasaron en GitHub Actions para el commit 9f1ea71eb5c683226fd9b7cd5a52ed38340721b0. Las pruebas utilizan respuestas y cifrado simulados. Las nuevas funciones tienen comprobaciones adicionales en CI.
No se han probado DPAPI, Windows SAPI, Piper, Whisper, cámara, UI Qt ni Ollama real en el equipo del usuario. La edición sigue siendo una preview.

## Pendiente
Pipeline completo de MARK 58, detector ligero de activación, dúplex y cancelación de eco avanzada, agentes multipropósito con planificación, plugins ejecutables auditados, control remoto móvil seguro, control de aplicaciones más amplio con confirmación y reversión, sincronización labial fonética y control en tiempo real de cámara, instalador EXE y verificación integral en Windows. El PC apagado no puede ejecutar inferencia local. No se requiere suscripción ni API de pago; puede haber consumo eléctrico, hardware y descargas.
