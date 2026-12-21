# JARVIS Call · Acer Aspire

Esta variante usa la cuenta de llamadas de Android Telecom para hablar con el asistente del móvil en primer plano. La voz se procesa en el teléfono. El ordenador recibe peticiones de estado y activación, sin audio, archivos ni comandos de consola. No hay número de operadora ni llamada de audio entre dos dispositivos. Si sales de JARVIS se cierra la llamada. La variante sin conexión sigue disponible por separado.

## Primera prueba en casa

1. En el Acer, abre PowerShell y ejecuta `(Get-NetAdapter -Name 'Wi-Fi').MacAddress`. Usa la dirección actual de la red doméstica. Si Windows la cambia, actualízala en JARVIS.
2. En el Samsung usa la variante JARVIS Call con los permisos de instalación autorizados. Conecta ambos a la misma Wi-Fi doméstica sin aislamiento. Abre **Llamar a JARVIS · Mi Acer → Configurar mi Acer**. Solo rellena la MAC para esta prueba.
3. En **Diagnóstico de red** comprueba que detecta la red. Con el cargador enchufado y la tapa abierta, suspende el Acer y espera un minuto.
4. Abre **Llamar a JARVIS · voz y micrófono**, acepta el permiso de micrófono y di «Enciende mi ordenador». Autoriza con biometría fuerte o la credencial del teléfono. También puedes pulsar **Despertar por Wi-Fi** sin usar voz. Si la escucha termina, pulsa Mic. La voz necesita reconocimiento y voz española sin conexión en el dispositivo.
5. Comprueba el portátil. La pantalla puede seguir apagada. El envío UDP no confirma la reactivación. Si necesitas verificarla, usa el agente opcional. Para colgar pulsa el contador de llamada.

El controlador, la alimentación y el firmware determinan si funciona desde suspensión S0. No se garantiza el arranque desde apagado o hibernación. No cambies la BIOS para esta prueba.

## Confirmar que el Acer responde

Con Python 3 instalado, deja Acer.cmd y jarvis_power.py en la misma carpeta del PC. Abre Acer.cmd, introduce la IPv4 privada de Wi-Fi que muestra y pulsa Intro en el campo de clave para crear una. Guarda esa IP y la clave en **Configurar mi Acer**. No compartas la clave ni capturas de ella. La consola debe permanecer abierta. Ctrl+C detiene el agente. Al reiniciar puedes generar una nueva clave y actualizarla en el móvil.

Prueba **Comprobar el Acer** con el portátil despierto antes de suspenderlo. El agente usa UDP 39450 en la dirección seleccionada. Si el cortafuegos lo bloquea, limita el acceso a tu teléfono en la red privada autorizada. No abras puertos al exterior. La respuesta prueba que el agente está activo, sin demostrar que el envío causara la reactivación. Una respuesta tras pulsar Despertar fuera de llamada puede iniciar una llamada local de aviso con la app visible.

## Desde fuera de casa

Se necesita una VPN privada ya configurada y un segundo equipo autorizado siempre encendido en la red del Acer con Python 3. La app comprueba que haya VPN activa. El router de O2 por sí solo no está verificado. El portátil que duerme no puede ser su propio intermediario.

En ese segundo equipo usa direcciones reales de su interfaz VPN y su red local. Ejemplo de ejecución con valores ficticios:

```
python jarvis_power.py --bind 100.64.0.8 --relay-lan 192.168.1.3/24 --mac 02-10-20-30-40-50
```

Guarda la IP VPN y la clave nueva del intermediario en el móvil. Restringe UDP 39451 al Samsung en la VPN. Para verificar también el estado remoto ejecuta el agente del Acer con su propia IP VPN y otra clave. El formulario guarda una IP de estado a la vez. Di «Enciende mi ordenador en remoto» o elige **Despertar mediante VPN**.

El protocolo autentica las peticiones y respuestas con HMAC-SHA256 y un desafío de un solo uso. Solo acepta la MAC configurada. La VPN aporta confidencialidad al trayecto remoto. El paquete mágico local es visible en la LAN. Las claves del teléfono se cifran con Android Keystore. Para revocar el acceso detén el agente, cambia la clave y usa **Olvidar configuración**.

## Comprobaciones de desarrollo

Desde android-independent, ejecuta `python power/test_power.py` con JDK 17 y `gradle :app:testDebugUnitTest :app:assembleCall :app:assembleDebug` con SDK 36. La variante call produce un APK sin firmar. Usa una firma autorizada para distribuirlo. La activación por palabra requiere el modelo Vosk de la compilación original. Las órdenes de encendido y estado funcionan sin cargar un modelo generativo.
