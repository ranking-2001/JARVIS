# JARVIS 7.0 — modo local experimental

Adaptación personal no comercial de Shadelight JARVIS MARK IX, derivado de FatihMakes. Se mantienen los créditos y las condiciones CC BY-NC 4.0 de LICENSE y NOTICE.md. Los archivos originales no se han modificado en esta rama.

## Cambios
- Nuevo punto de entrada JARVIS_LOCAL.pyw, usando el HUD original de PyQt6.
- Conversación de texto mediante Ollama en 127.0.0.1:11434; modelo configurable.
- Grabación explícita de seis segundos con Whisper local. Voz opcional de Windows SAPI.
- Contexto temporal limitado a cuatro pares de mensajes; sin ejecución de herramientas por el modelo.
- Sin uso de Gemini en este punto de entrada. No inicia servidor remoto ni tareas automáticas.

## Requisitos
Python 3.11/3.12 en Windows, Ollama abierto y un modelo local instalado. Instalar las dependencias de requirements.txt y faster-whisper en un entorno dedicado. La primera descarga de Whisper necesita Internet. La voz depende de las voces instaladas en Windows.
Ejecutar JARVIS_LOCAL.pyw con pythonw del entorno. El original main.py permanece intacto y sigue necesitando Gemini.

## Estado
Pruebas unitarias del cliente: python -m unittest test_local_chat.
No probado todavía en Windows real, ni con micrófono ni con un modelo Ollama real. No es un instalador EXE. La activación por palabra, la visión por IA, el control remoto, la memoria persistente y las herramientas del sistema no están conectados a este motor. No confundir la interfaz heredada con funcionalidades ya adaptadas.
