# JARVIS Mobile · edición independiente 1.0 alpha 6

## Alpha 6 · autonomía
El reactor queda estático en espera. Sin cargar, la escucha dura hasta dos minutos con un 11–20 % de batería y se detiene al 10 % o menos. El ahorro del sistema también limita la escucha a dos minutos. El límite normal es diez minutos. La sesión revisa estos límites cada 15 segundos sin prolongar la duración autorizada. Estado muestra la duración y el nivel de batería de todo el teléfono al inicio y al final de la última sesión. No mide el consumo exclusivo de JARVIS.

## Alpha 5
Pulsa Hey Jarvis y confirma para iniciar una sesión de hasta diez minutos. Si Android solicita permisos, vuelve a pulsar Hey Jarvis después de concederlos. Di «Hey Jarvis» y espera la notificación. Vosk reconoce la frase en inglés y el dictado posterior usa el servicio local en español. Detener finaliza la escucha. La sesión no se reinicia al arrancar. Las compilaciones de GitHub incluyen vosk-model-small-en-us-0.15 de Alpha Cephei (Apache 2.0) y Qwen3.

Proyecto Android nativo separado de JARVIS Windows. No necesita PC, Ollama en red, cuentas de servicio ni API de pago. La IA procesa el texto en el propio teléfono con LiteRT-LM y CPU. La edición de escritorio permanece intacta.

## Funciones
- Estado muestra los recursos disponibles, el modelo, la voz y los permisos. Probar chat envía un saludo local sin modificar el borrador ni solicitar permisos.
- Reactor procedural original, indicador de estado, chat local en español.
- Sin modelo: hora, fecha, saludo, ayuda, notas y agenda funcionan de forma determinista. No se simula una IA generativa.
- Con un modelo compatible: preguntas abiertas y contexto acotado de hasta seis turnos recientes; la IA no recibe herramientas de control. Las respuestas pueden contener errores y no tienen acceso a noticias actuales.
- Selección explícita de un archivo `.litertlm` autorizado por el usuario mediante el selector estándar de Android, validación de carga y límite de tamaño, liberación y eliminación del modelo.
- Reconocimiento de voz de Android estrictamente en el dispositivo cuando está disponible; pulsa Mic con el campo vacío y di «Hey Jarvis, qué hora es» para enviar directamente. Sin ese prefijo el texto queda para revisar. Solo escucha una frase con la app abierta. Síntesis opcional con una voz española local existente.
- Notas editables y eliminables, cifradas con AES-GCM/Android Keystore. Solo se incluyen en el contexto si se activa el interruptor de memoria. El chat no se archiva automáticamente.
- Agenda y recordatorios locales con WorkManager y notificaciones voluntarias. Los avisos son aproximados, no alarmas exactas.
- No hay permiso INTERNET, ubicación, acceso de administrador, accesibilidad, grabación de fondo ni controles para eludir restricciones. La aplicación se instala y utiliza únicamente por los mecanismos y autorizaciones de Android correspondientes.

## Modelo y compatibilidad
Android 12 o superior. Se recomienda comenzar con un modelo pequeño (0,6–1B parámetros); como referencia, Qwen3-0.6B en formato LiteRT-LM tiene una variante de alrededor de 614 MB. El archivo debe ser compatible con LiteRT-LM 0.19.1/CPU. La compilación de prueba de GitHub incluye Qwen3-0.6B de LiteRT Community con licencia Apache 2.0. En Modelo elige Preparar Qwen3. La copia privada requiere unos 614 MB adicionales. Las compilaciones locales sin estos recursos mantienen la importación manual. La RAM y el rendimiento reales dependen del dispositivo y del archivo. Si hay poca RAM, se impide cargar el modelo. La importación utiliza espacio privado adicional y restringe los archivos a 40–1600 MB.

Los modelos pequeños no equivalen a ChatGPT y pueden equivocarse. La instrucción del asistente pide respuestas apropiadas y seguras, pero un modelo local no garantiza que todas sus respuestas lo sean. Mantén las autorizaciones y supervisión normales.

## Desarrollo
- Kotlin, Android Gradle Plugin 8.13.2, JDK 17, Android SDK 36.
- El proyecto se encuentra en `android-independent/` del repositorio; las pruebas se ejecutan en GitHub Actions de esta rama. No se publica automáticamente una aplicación instalable.
- La primera versión no incluye cámara, activación permanente por voz, control del sistema, acceso a archivos ajenos ni sincronización con el PC.
- Pendiente: ejecutar el modelo real y probar la voz, cifrado, notificaciones y respuesta visual en el Samsung autorizado.

## Referencias
- https://developers.google.com/edge/litert-lm/android
- https://huggingface.co/litert-community/Qwen3-0.6B
- https://developer.android.com/reference/android/speech/SpeechRecognizer
- https://developer.android.com/develop/background-work/background-tasks/persistent

El código móvil es original y respeta los créditos/licencias del repositorio padre. Las dependencias y los modelos tienen sus propias condiciones y el APK incluye la licencia del modelo.

## Alpha 2 · órdenes sin modelo
Escribe «Anota repasar Historia», «Recuérdame en 20 minutos estudiar» o «Avísame mañana a las 18:00 ir a pádel». También puedes dictar y revisar el texto antes de enviarlo. La app muestra una confirmación con el contenido y la fecha antes de guardar. Cancelar recupera el borrador. «Mis notas» y «Mi agenda» abren sus pestañas sin añadir contenido al historial del modelo. Si omites el día, se propone la próxima aparición de esa hora. Los plazos relativos admiten de un minuto a siete días.
