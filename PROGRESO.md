# JARVIS 11.0 · Sincronización de desarrollo
Base 9.0 eb98b89. Solo la entrada local JARVIS_LOCAL.pyw. Se conserva VERSION del proyecto original. Uso personal CC BY-NC 4.0, créditos en NOTICE.md. Referencia funcional FatihMakes/Mark-LVIII sin importar código ni recursos.

## Fase 1
90 pruebas previas. Enrutamiento opcional por petición, presupuesto de RAM, modo ligero con liberación en Ollama, reintento sin mezclar respuestas, revisión de controles ocultos y huella de extensiones declarativas. Se mantienen los cuatro proveedores locales y el filtro de propuestas con confirmación. Falta medir aciertos con modelos y hardware reales. Continuar con audio y panel móvil.

## Fase 2
96 pruebas superadas en Linux. Cancelación parcial del eco de Piper por correlación temporal y estimación de ganancia a 16 kHz, probada con mezcla sintética de dos señales. Articulación del avatar por tramos sonoros y pausas. Caché con reinicio de detector ligero. Quedan latencia de activación, dúplex sostenido, eco acústico real y ajuste fonético. HUD Qt abierto y cerrado fuera de pantalla en Linux. Los atajos de Windows fallaron en Linux. Prueba real de modelo con selección automática, Qwen 2.5 3B por Ollama devolvió Roma en siete actualizaciones y 23,48 s. Respondió con una frase aunque se pidió solo el nombre. Siguiente fase, controles y dashboard.

## Fase 3
99 pruebas superadas y sesión HTTPS real en interfaz privada con certificado temporal verificado, credencial incorrecta rechazada, solicitud, bloqueo de segunda solicitud, respuesta y revocación. JS validado con Node. Nuevos controles de volumen y ventanas de VS Code y GitHub Desktop, destino de búsqueda elegido por usuario, recordatorios por grupos de días, preferencias explícitas por clave, advertencia de citas duplicadas, conservación del final del borrador y recorte de pantalla antes de confirmar. Quedan navegador de teléfono físico, controles Win32 y prueba visual con modelo multimodal. Siguiente fase, empaquetado.

## Fase 4
NSIS compilado. Comprobados PE gráfico, archivo 7-Zip, 23 archivos extraídos idénticos y 99 pruebas del contenido extraído. HUD extraído arrancado en Qt offscreen. Falta ejecutar el instalador en Windows, comprobar los accesos, DPAPI, actualizaciones, reparación y desinstalación. El perfil 10 se almacena separado de 9.0. No hay migración automática. El actualizador exige CI verde y archivos de la edición 10. Pendiente comprobar CI remota y descarga.

## Fase 5
GitHub Actions 50252619168 de la revisión 5d6bf7f completó núcleo Linux y Windows, DPAPI y HUD Qt sin pantalla. Se agregó preparación voluntaria de Ollama y Qwen 3B al asistente, manual LOCAL.md y prueba de instalación, reparación y desinstalación NSIS en un ejecutor desechable. El paquete actualizado vuelve a superar extracción, comparación, HUD y 99 pruebas en Linux. Comprobar el resultado de la nueva ejecución en GitHub Actions antes de considerar verificado NSIS en Windows.

## Diagnóstico de CI
50252754879 instaló el EXE en Windows pero falló al comparar runtime10.py con el árbol de trabajo. El ejecutor puede convertir LF en CRLF. Se sustituye la comparación por una más estricta de los 23 archivos contra bytes del commit con git show. Se mantiene la comprobación SHA-256 del EXE. Pendiente el resultado de reparación y desinstalación.


## Sincronización 20/12/2026

El workflow 50252926465 del commit afc0d7a terminó correctamente. Se conserva la base 10 y se continúa en development/jarvis-11. Se han portado el Reactor Pro y la selección de región del copiloto visual a las APIs reales de esta rama. La instancia única y la espera por voz ya existían, por lo que no se han sobrescrito con parches de otra arquitectura.

Se guardan aparte los experimentos de escritorio de la variante Mark LVIII para evitar perder código sin afirmar que son compatibles con esta edición. El instalador de la nueva rama se construye en CI desde fuentes; el ejecutable histórico de la base 10 queda intacto. Los resultados nuevos deben comprobarse en Actions. El hardware del usuario no se ha probado.
