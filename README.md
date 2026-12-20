> **JARVIS 11.0 (rama de desarrollo local):** consulta [LOCAL.md](LOCAL.md) para el cliente Ollama, Reactor Pro, copiloto visual e instalación. Esta rama conserva la documentación histórica del proyecto original a continuación. El instalador versionado de JARVIS 10 no es un instalador actualizado de JARVIS 11; el nuevo se construye en [Actions](https://github.com/ranking-2001/JARVIS/actions).

<div align="center">

# J.A.R.V.I.S.

### MARK IX · AUTOMATION

**Just A Rather Very Intelligent System**

*Asistente de voz para Windows, en español, con audio nativo en tiempo real.*

[![Versión](https://img.shields.io/badge/versión-1.2.0-00d4ff?style=for-the-badge)](CHANGELOG.md)
[![Generación](https://img.shields.io/badge/MARK-IX-1f6feb?style=for-the-badge)](#-generaciones)
[![Python](https://img.shields.io/badge/python-3.11%20|%203.12-3776ab?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org)
[![Windows](https://img.shields.io/badge/windows-10%20|%2011-0078d4?style=for-the-badge&logo=windows&logoColor=white)](#requisitos)
[![Licencia](https://img.shields.io/badge/licencia-CC%20BY--NC%204.0-ffcc00?style=for-the-badge)](LICENSE)
[![Estrellas](https://img.shields.io/github/stars/Shadelight/JARVIS?style=for-the-badge&color=ffcc00)](https://github.com/Shadelight/JARVIS/stargazers)

<img src="docs/captura-hud.png" alt="Interfaz principal de JARVIS" width="880">

</div>

---

> *«Sometimes you gotta run before you can walk.»*
> — Tony Stark

---

## 🎯 Qué es

Un asistente de voz de escritorio que oye, ve y controla el ordenador. Conversación por voz en tiempo real mediante la API Live de Gemini, con audio nativo bidireccional — no es texto a voz encadenado a un reconocedor, sino un flujo de audio continuo en ambos sentidos, y se nota en la latencia.

Habla español de forma nativa: personalidad, interfaz, informes y avisos. Se dirige a ti como **señor**, porque hay cosas que no se negocian.

---

## ✨ Capacidades

### Voz y conversación

| | |
|---|---|
| 🎙️ **Voz en tiempo real** | Audio nativo bidireccional, latencia baja, interrupción instantánea |
| 🧠 **Memoria persistente** | Recuerda proyectos, preferencias y contexto entre sesiones |
| 🌅 **Informe matutino** | Al arrancar: saluda, da la hora, recuerda lo de ayer y trae titulares |
| 🔔 **Proactividad** | Consciente de la hora y de tus proyectos, con rotación para no repetirse |
| 👁️ **Visión** | Captura de pantalla y webcam analizadas en la misma sesión |
| 💬 **Conversación aparte** | Lo hablado en tipografía de lectura; la traza técnica en su propio registro |

### Escritorio

| | |
|---|---|
| ⌨️ **Atajos globales** | Funcionan con Chrome, VS Code o lo que tengas delante |
| 🎤 **Dictado global** | Mantén pulsado, habla, suelta — el texto aparece donde esté el cursor |
| ⚡ **JARVIS Mini** | Ventana rápida tipo Spotlight para preguntar sin abrir todo |
| 📥 **Bandeja del sistema** | Sigue escuchando con la ventana cerrada |
| 🖥️ **Control del sistema** | Aplicaciones, volumen, brillo, wifi, apagado, atajos |

### Herramientas

| | |
|---|---|
| 🔍 **Búsqueda web** | Noticias, investigación, precios y comparativas |
| 📂 **Archivos** | Lee, resume y responde sobre documentos locales |
| 💻 **Código** | Revisión, depuración y generación |
| 🌐 **Navegador** | Abre URLs, navega y controla pestañas por voz |
| ⏰ **Recordatorios** | Notificaciones programadas del propio Windows |
| 🔁 **Tareas recurrentes** | Órdenes que JARVIS ejecuta solo: cron, intervalo o fecha única |
| 📊 **Monitorización** | CPU, RAM, GPU, **VRAM** y temperatura, con avisos hablados |
| 📱 **Panel remoto** | Control desde el móvil emparejando por código QR |

---

## 🖼️ Capturas

<div align="center">

**JARVIS Mini** — pregunta rápida sin abrir la interfaz completa

<img src="docs/captura-mini.png" alt="JARVIS Mini" width="560">

**Configuración → Atajos** — todo reasignable, con detección de conflictos

<img src="docs/captura-atajos.png" alt="Panel de atajos" width="420">

</div>

---

## 🦾 Generaciones

Los números **MARK** son un homenaje a las armaduras de Iron Man, no una nomenclatura canónica: en el MCU, JARVIS nunca tuvo versiones numeradas — los Mark pertenecen a los trajes. Aquí marcan saltos grandes de capacidad, mientras SemVer lleva la cuenta real de las entregas.

| Generación | Versión | Nombre en clave | Qué trajo |
|---|---|---|---|
| **MARK I** | `0.1.0` | PROTOTYPE | Primer prototipo funcional |
| **MARK II** | `0.5.0` | INTEGRATION | Voz en tiempo real con Gemini Live |
| **MARK III** | `0.7.0` | TRANSLATION | Español nativo de punta a punta |
| **MARK IV** | `0.8.0` | DESKTOP | Bandeja del sistema e icono propio |
| **MARK V** | `0.9.0` | SHORTCUTS | Atajos globales configurables |
| **MARK VI** | `0.9.5` | DICTATION | Dictado global con pegado automático |
| **MARK VII** | `1.0.0` | AUTONOMOUS | JARVIS Mini |
| **MARK VIII** | `1.1.0` | WORKSPACE | Conversación separada · VRAM |
| **MARK IX** | `1.2.0` | **AUTOMATION** | **Tareas recurrentes · versión actual** |

Los siguientes hitos reservan sus nombres: **MARK L · NANOTECH** para una reescritura profunda de la arquitectura, y **MARK LXXXV · ENDGAME** para el día en que esto haga todo lo que promete.

---

## 🚀 Instalación

```bash
git clone https://github.com/Shadelight/JARVIS.git
cd JARVIS
python setup.py
python main.py
```

`setup.py` instala las dependencias y los navegadores de Playwright. Al primer arranque se abre el asistente de configuración: pega tu clave de Gemini y elige el sistema operativo.

> **Clave API gratuita** en [Google AI Studio](https://aistudio.google.com/apikey). Empieza por `AIza`.
> Se guarda en `config/api_keys.json`, que está en `.gitignore` — nunca llega al repositorio.

### Requisitos

| | |
|---|---|
| **Sistema** | Windows 10 u 11 |
| **Python** | 3.11 o 3.12 |
| **Micrófono** | Necesario para la voz |
| **Clave API** | Gemini, gratuita |
| **GPU** | Opcional — acelera el dictado local |

---

## ⌨️ Atajos

Todos reasignables desde **⚙ Personalizar asistente → Atajos de teclado**, o desde el menú de la bandeja. Se aplican sin reiniciar.

| Acción | Predeterminado | Estado |
|---|---|---|
| Mostrar / ocultar JARVIS | `Ctrl + Alt + J` | Activo |
| Activar / silenciar micrófono | `Ctrl + Alt + M` | Activo |
| Dictado (mantener pulsado) | `Ctrl + Shift + Space` | Activo |
| JARVIS Mini | `Ctrl + Alt + Space` | Activo |
| Cancelar respuesta | `Ctrl + Alt + X` | Activo |
| Hablar con JARVIS (Mini) | `Ctrl + Space` | Desactivado |

> **Por qué `Ctrl + Space` viene desactivado:** lo usan el conmutador de idioma de Windows y el autocompletado de casi todos los editores. Registrarlo se lo quitaría a esas aplicaciones en todo el sistema. Está listo — basta marcar la casilla.

El panel rechaza teclas sueltas, detecta choques entre atajos y avisa cuando Windows ya tiene una combinación ocupada.

---

## 🎤 Dictado global

Mantén `Ctrl + Shift + Space`, habla, suelta. El texto aparece donde estuviera el cursor: Chrome, WhatsApp Web, VS Code, Word.

Se pega por portapapeles más `Ctrl+V`, no simulando el texto tecla a tecla — es inmediato y no se atraganta con acentos ni con la ñ. **Lo que tuvieras copiado se restaura después.**

**Tres estilos**, en `dictation_style`:

| | |
|---|---|
| `literal` | Lo que se oyó, sin tocar. No usa la red |
| `limpio` | Puntuación, mayúsculas, fuera muletillas *(por defecto)* |
| `profesional` | Registro de correo de trabajo, horas en formato numérico |

**Tres destinos**, en `dictation_after`:

| | |
|---|---|
| `pegar` | Directo a la ventana activa *(por defecto)* |
| `revisar` | Ventana flotante editable antes de pegar |
| `copiar` | Solo al portapapeles |

La transcripción corre en local con Whisper. El registro guarda un extracto de 60 caracteres, nunca el dictado completo.

---

## ⚙️ Configuración

Todo vive en `config/api_keys.json`, ignorado por git. Tienes una plantilla en `config/api_keys.json.example`.

```jsonc
{
    "os_system": "windows",
    "assistant_name": "JARVIS",
    "user_name": "",                    // vacío = «señor»
    "ui_color": "#00d4ff",
    "gemini_enabled": true,             // pausar sin borrar la clave
    "tray_enabled": true,
    "dictation_enabled": true,
    "dictation_style": "limpio",
    "dictation_after": "pegar",
    "stt_model": "base",
    "hotkeys": {
        "toggle_window":     { "enabled": true,  "keys": "ctrl+alt+j" },
        "toggle_microphone": { "enabled": true,  "keys": "ctrl+alt+m" },
        "dictation":         { "enabled": true,  "keys": "ctrl+shift+space" },
        "mini_mode":         { "enabled": true,  "keys": "ctrl+alt+space" },
        "interrupt":         { "enabled": true,  "keys": "ctrl+alt+x" },
        "talk":              { "enabled": false, "keys": "ctrl+space" }
    }
}
```

La clave API y el interruptor de conexión también se editan desde la interfaz, sin tocar el JSON.

---

## 🔒 Seguridad

- La clave de Gemini vive solo en `config/api_keys.json`, ignorado por git. **Nunca ha entrado en el historial del repositorio.**
- El panel remoto genera **su propio certificado TLS en cada máquina** al arrancar. No se distribuye ninguna clave privada compartida.
- El registro de actividad guarda un extracto de 60 caracteres del dictado, nunca el texto completo.
- Los atajos globales exigen al menos un modificador: registrar una tecla suelta la inutilizaría en todo el sistema.

---

## 🗂️ Estructura

```
JARVIS/
├── main.py                    Bucle principal, sesión Live, audio, herramientas
├── ui.py                      Interfaz PyQt6 — HUD, Mini, paneles, overlays
├── VERSION                    Fuente única de versión
├── core/
│   ├── version.py             Generaciones MARK y SemVer
│   ├── prompt.txt             Personalidad y enrutado de herramientas
│   ├── tray.py                Icono, bandeja y atajos globales
│   ├── hotkeys.py             Esquema, migración y conflictos de atajos
│   ├── dictation.py           Dictado global, transcripción y pegado
│   ├── stt.py / tts.py        Motores de voz
│   └── installer.py           Instalador de dependencias
├── actions/                   20 módulos de herramientas
├── memory/                    Memoria persistente
├── dashboard/                 Panel remoto para el móvil
└── docs/                      Capturas
```

---

## 🧪 Pruebas

```bash
python test_tareas.py       # 11 comprobaciones — cron, vencimiento y persistencia
python test_conversacion.py # 7 comprobaciones — panel y reparto del registro
python test_atajos.py       # 9 comprobaciones — esquema, migración, conflictos
python test_mini.py         # 7 comprobaciones — JARVIS Mini
python test_dictado.py      # 5 comprobaciones — dictado y portapapeles
python test_escritorio.py   # bandeja, icono y parseo de atajos
python test_config_ui.py    # clave API y conexión
```

Las pruebas de dictado **nunca envían un `Ctrl+V` real** — sustituyen esa función por un doble, para no pegar texto en la ventana que tengas delante.

---

## 🗺️ Hoja de ruta

- [ ] Cifrado de la clave API con DPAPI de Windows
- [ ] Inicio con Windows configurable
- [x] Automatizaciones recurrentes
- [ ] Historial de comandos y transcripciones
- [x] Conversación separada del registro técnico
- [x] Monitor de VRAM
- [ ] Barra lateral con navegación real
- [ ] Paneles colapsables y redimensionables
- [ ] Instalador `.exe` y publicación en GitHub Releases

---

## 🔁 Tareas recurrentes

Díselo hablando y JARVIS lo programa solo:

> «Todos los días a las nueve dime el tiempo de Madrid»
> «Cada dos horas recuérdame estirar»
> «Los lunes a las ocho dame las noticias»

Tres tipos: `cron` con los cinco campos —`0 8 * * 1-5`, listas, rangos y pasos—,
`intervalo` en segundos con mínimo de 60, y `una_vez` con fecha ISO. Se guardan
en SQLite y **sobreviven a los reinicios**. Al vencer, el texto entra en la sesión
como si se lo hubieras dicho tú, así que JARVIS puede *hacer* algo, no solo avisar.

Distinto de los recordatorios: aquellos son un aviso único del sistema operativo;
estos son órdenes que el asistente ejecuta.

---

## 🙏 Créditos

Este proyecto es una versión derivada del asistente **Mark L** creado por **FatihMakes**.

**Proyecto original**
[github.com/FatihMakes/Mark-L](https://github.com/FatihMakes/Mark-L) · [@FatihMakes en YouTube](https://www.youtube.com/@FatihMakes)

Todo el mérito de la arquitectura base, la integración con Gemini Live, el HUD original y los módulos de herramientas corresponde a su autor.

**Esta edición** aporta la traducción íntegra al español, la integración de escritorio — bandeja, icono y atajos globales —, el dictado global, JARVIS Mini, la configuración de clave API e interruptor de conexión, el sistema de atajos reasignables, la generación de certificados por máquina y la batería de pruebas.

El programador de tareas está adaptado de [OpenJarvis](https://github.com/open-jarvis/OpenJarvis) (Apache 2.0), del equipo de Stanford.

Todos los avisos de copyright y las condiciones de los proyectos originales se mantienen conforme a sus licencias.

---

## ⚠️ Licencia

**Creative Commons BY-NC 4.0** — uso personal y no comercial.

Heredada del proyecto original, cuya licencia declarada es la misma. Puedes usar, modificar y redistribuir esta versión siempre que **atribuyas al autor original**, **indiques los cambios** y **no le des uso comercial**.

Consulta [LICENSE](LICENSE) y [NOTICE.md](NOTICE.md).

«J.A.R.V.I.S.», «Iron Man» y «Mark» son propiedad de Marvel Characters, Inc. Este proyecto no está afiliado a Marvel ni cuenta con su respaldo, y no distribuye ningún material gráfico o audiovisual de su propiedad.

---

<div align="center">

*«I am Iron Man.»*

**JARVIS MARK IX · AUTOMATION**

</div>
