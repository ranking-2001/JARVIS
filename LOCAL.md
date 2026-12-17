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

## Validación
11 pruebas unitarias del cliente y almacenamiento pasaron en Python con respuestas y cifrado simulados, comprobando hashes Git b08c707357c721c055bc7d26f84888a58d5fea5c y 092ae304a236cda1ac1d1ecadfdf8d1c71809f90.
No se han probado DPAPI, Windows SAPI, Piper, Whisper, cámara, UI Qt ni Ollama real en el equipo del usuario. La edición sigue siendo una preview.

## Pendiente
Pipeline completo de MARK 58, detector ligero de activación, dúplex y cancelación de eco avanzada, agentes persistentes con planificación, plugins auditados, control remoto móvil seguro, control de aplicaciones más amplio con confirmación y reversión, rutinas recurrentes, instalador EXE y verificación integral en Windows. El PC apagado no puede ejecutar inferencia local. No se requiere suscripción ni API de pago; puede haber consumo eléctrico, hardware y descargas.
