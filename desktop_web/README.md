# JARVIS Web para PC

Extrae el ZIP completo. Con Python 3.11 o 3.12 y Ollama instalados, abre Ollama y ejecuta JARVIS_WEB.cmd desde la raíz. También funciona con python desktop_web/server.py. Mantén la consola abierta. Si no aparece la ventana, visita http://127.0.0.1:8765 en el mismo PC. Cierra el servidor con Ctrl+C. No requiere instalar paquetes de Python para usar la aplicación.

En Ajustes pulsa Actualizar modelos y selecciona uno ya instalado en Ollama. Si no tienes ninguno, puedes obtener un modelo gratuito con `ollama pull qwen2.5:1.5b` (requiere Internet y espacio en disco). La aplicación no descarga modelos. Las respuestas se generan mediante core/local_chat.py. Usa hasta cuatro intercambios anteriores y, solo si lo activas, hasta 6000 caracteres de memoria. Las notas no se añaden al contexto. El modelo no ejecuta acciones. Usa los paneles para gestionar datos.

Enter envía, Mayús+Enter crea una línea. El dictado deja el texto para revisar. Su disponibilidad y el posible uso de Internet dependen del navegador. La síntesis permite elegir voces locales. Los permisos se gestionan desde el navegador. Los recordatorios usan la hora del ordenador y requieren dejar abierta la pestaña. Las pestañas suspendidas pueden retrasar los avisos.

Usa una sola pestaña y el mismo perfil de navegador. Los datos se guardan en localStorage sin cifrado adicional. Borrar los datos del sitio elimina el historial y los registros. No introduzcas secretos. El servidor escucha en la interfaz local y no se debe exponer a una red. No requiere cuenta ni API de pago. Se aplican las licencias y créditos de NOTICE.md.

## Pruebas

En un entorno de prueba con los puertos 8765 y 11434 libres, Chrome y Playwright para Python, ejecuta python desktop_web/check.py. Para probar con Ollama real, inicia el servicio con un modelo instalado y establece REAL_OLLAMA=1 en ese entorno.
