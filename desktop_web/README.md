# JARVIS Web para PC

Extrae el ZIP completo. Con Python 3.11 o 3.12 y Ollama instalados, abre Ollama y ejecuta JARVIS_WEB.cmd desde la raíz. También funciona con python desktop_web/server.py. Mantén la consola abierta. Si no aparece la ventana, visita http://127.0.0.1:8765 en el mismo PC. Cierra el servidor con Ctrl+C. No requiere instalar paquetes de Python para usar la aplicación.

En Ajustes pulsa Actualizar modelos y selecciona uno ya instalado en Ollama. Si no tienes ninguno, puedes obtener un modelo gratuito con `ollama pull qwen2.5:1.5b` (requiere Internet y espacio en disco). La aplicación no descarga modelos. Las respuestas se generan mediante core/local_chat.py. Usa hasta cuatro intercambios anteriores y, solo si lo activas, hasta 6000 caracteres de memoria. Las notas no se añaden al contexto. El modelo no ejecuta acciones. Usa los paneles para gestionar datos.

Enter envía, Mayús+Enter crea una línea. El dictado deja el texto para revisar. Su disponibilidad y el posible uso de Internet dependen del navegador. La síntesis permite elegir voces locales. Los permisos se gestionan desde el navegador. Los recordatorios usan la hora del ordenador y requieren dejar abierta la pestaña. Las pestañas suspendidas pueden retrasar los avisos.

Usa una sola pestaña y el mismo perfil de navegador. Los datos se guardan en localStorage sin cifrado adicional. Borrar los datos del sitio elimina el historial y los registros. No introduzcas secretos. El servidor escucha en la interfaz local y no se debe exponer a una red. No requiere cuenta ni API de pago. Se aplican las licencias y créditos de NOTICE.md.

## Pruebas

En un entorno de prueba con los puertos 8765 y 11434 libres, Chrome y Playwright para Python, ejecuta python desktop_web/check.py. Para probar con Ollama real, inicia el servicio con un modelo instalado y establece REAL_OLLAMA=1 en ese entorno.

## JARVIS Call

Abre Llamadas. Para hablar con la IA pulsa Llamar a JARVIS, confirma el dictado y di una frase cada vez. Al terminar la respuesta hablada vuelve a escuchar. Di «cuelga» o pulsa Colgar. Esta modalidad se ejecuta en el PC y necesita Ollama, dictado y síntesis del navegador. La transcripción queda en el historial del PC, sin grabar audio en JARVIS.

Para hablar entre dos personas pulsa Emparejar dispositivo. De forma predeterminada el enlace sirve para probar dos ventanas del propio PC. Abre el enlace en la segunda ventana, pulsa Vincular y luego Llamar en cualquiera de ellas. La invitación dura tres minutos y solo sirve una vez. Mantén las páginas activas. Al cerrar una se pierde la vinculación. Los tonos se seleccionan por dispositivo. Usa auriculares.

### Segundo dispositivo en una red privada

El navegador del invitado necesita HTTPS de confianza y una ruta de audio directa. El servicio de invitados escucha únicamente en 127.0.0.1:8766. Si ya tienes una red privada con Tailscale y HTTPS autorizado, puedes ejecutar en una terminal del PC `tailscale serve 8766` y mantenerla abierta. Solo comparte el puerto de invitados. No publiques 8765 ni Ollama. En PowerShell, desde la carpeta de JARVIS, sustituye el ejemplo por el origen HTTPS privado exacto mostrado por Serve.

```powershell
$env:JARVIS_CALL_ORIGIN = "https://equipo.ejemplo.ts.net"
.\JARVIS_WEB.cmd
```

Escanea el nuevo QR desde un dispositivo autorizado de la red privada y pulsa Vincular. No compartas la invitación. El invitado solo recibe la página de audio y señalización. No hay acceso remoto al historial, modelo o encendido. Sin servidores TURN algunas redes bloquean el audio. No hay llamadas de operadora ni recepción garantizada en segundo plano.

### Wake-on-LAN

Para despertar otro PC de tu red doméstica configura en el equipo emisor encendido, antes de abrir JARVIS, la variable de sesión de PowerShell `$env:JARVIS_WAKE_MAC = "02:11:22:33:44:55"`, sustituyendo el ejemplo por la MAC del receptor autorizado. En Llamadas pulsa Despertar otro PC y confirma. Se envía un paquete UDP de difusión al puerto 9. El receptor debe ser compatible y tener Wake-on-LAN habilitado. Un PC apagado no puede ejecutar este servidor para despertarse a sí mismo.

El ZIP de pruebas incluye Segno para el QR. Desde el código fuente, instala segno con `python -m pip install segno` o usa el enlace escrito.

## Llamadas telefónicas en Windows 11
 
En la pantalla inicial pulsa **＋ Contacto** una sola vez por persona. Después pulsa su nombre o activa el micrófono con el cuadro vacío y di «Jarvis, llama a mamá». Comprueba el número y pulsa **Llamar**. Si falta el contacto, JARVIS te pedirá su número. Windows puede pedir elegir un marcador.

Vincula tu Android en Enlace Móvil, activa Bluetooth en ambos equipos y comprueba la sección Llamadas. Microsoft explica la configuración en https://support.microsoft.com/es-es/windows/apps/make-and-receive-phone-calls-from-your-pc

En JARVIS abre Llamadas → Teléfono · SIM del móvil. Introduce el número o guarda un alias en Contactos de JARVIS. Para preparar una llamada puedes escribir «Jarvis, llama a mamá» y pulsar Enviar, o decirlo durante una sesión con la IA. La agenda de alias se guarda en el navegador de este PC. El dictado puede procesar audio en servidores del navegador. Las órdenes reconocidas se resuelven antes de consultar a Ollama.

Comprueba siempre el número. **Copiar y abrir Enlace Móvil** copia el número al portapapeles y solicita a Windows que abra la aplicación de Microsoft. En Llamadas pega con Ctrl+V y pulsa el botón de llamada. Si Windows no abre la aplicación, hazlo desde Inicio. **Llamar** solicita el controlador de enlaces tel: elegido en tu ordenador. Puede abrir otra aplicación o iniciar la llamada inmediatamente. Usa la primera opción para elegir específicamente Enlace Móvil.

La tarifa es la de tu operador si usas la SIM. JARVIS no confirma que la llamada se haya establecido ni controla su audio o finalización. Los números cortos, códigos especiales y extensiones quedan fuera del marcador. Para emergencias usa el teléfono directamente.

## Llamadas entrantes de JARVIS

En **Llamadas**, activa **Permitir llamadas de JARVIS** y pulsa **Probar llamada**. El permiso empieza apagado y se recuerda en este navegador. Puedes desactivarlo en el panel o durante un aviso. Permite llamadas internas cuando venzan recordatorios a cualquier hora y, si lo activas, un resumen diario a la hora local elegida. No autoriza llamadas de pago, el uso del micrófono ni llamadas de terceros. Las llamadas WebRTC manuales siguen su propio proceso de vinculación.

Acepta para ver el mensaje y oírlo si hay una voz española local disponible. El botón Hablar con JARVIS abre la conversación con el modelo del PC tras pedir permiso. Cuando estás ocupado, los recordatorios conservan el aviso normal. Una llamada sin responder deja de sonar tras 45 segundos. El registro queda en Recordatorios. El resumen requiere que la página esté activa en el minuto elegido.

Para reflejar el aviso en una sesión vinculada, activa el permiso en ambas páginas y marca **Avisar también al dispositivo vinculado** en el ordenador. El invitado recibe un aviso genérico sin la agenda. Se limita a uno cada 30 segundos. Mantén las páginas abiertas y el PC despierto. El navegador puede pausar el sonido, la ejecución o las notificaciones en segundo plano. Los avisos de JARVIS no cambian el identificador telefónico de tu operador.
