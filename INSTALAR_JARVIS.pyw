"""Graphical Windows installer for the experimental local edition.
Installs only into .venv-local next to this file; no administrator privileges.
"""
import os
import queue
import subprocess
import sys
import threading
import tempfile
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".venv-local"
PY = ENV / "Scripts" / "python.exe"
PYW = ENV / "Scripts" / "pythonw.exe"
LOG = ROOT / "instalacion-local.log"
events = queue.Queue()

def python_version(command):
    """Probe an interpreter without opening a console."""
    try:
        result = subprocess.run(
            [*command, "-c", "import sys; print('%d.%d' % sys.version_info[:2])"],
            capture_output=True, text=True, timeout=12,
            creationflags=subprocess.CREATE_NO_WINDOW, check=True)
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None

def find_python():
    """Find a compatible installed interpreter independently of .pyw association."""
    if sys.version_info[:2] in ((3, 11), (3, 12)):
        # pythonw.exe has no console stdout; prefer the sibling python.exe.
        current = Path(sys.executable).with_name("python.exe")
        if current.is_file() and python_version([str(current)]) in ("3.12", "3.11"):
            return [str(current)]
    for version in ("3.12", "3.11"):
        digits = version.replace(".", "")
        candidates = [["py", "-" + version]]
        local = os.environ.get("LOCALAPPDATA")
        if local:
            candidates.append([str(Path(local) / "Programs" / "Python" / ("Python" + digits) / "python.exe")])
        for key in ("ProgramFiles", "ProgramFiles(x86)"):
            directory = os.environ.get(key)
            if directory:
                candidates.append([str(Path(directory) / ("Python" + digits) / "python.exe")])
        # Python installations registered via PEP 514, including custom paths.
        try:
            import winreg
            for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
                for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
                    try:
                        with winreg.OpenKey(hive, chr(92).join(("Software", "Python", "PythonCore", version, "InstallPath")), 0, winreg.KEY_READ | view) as reg:
                            try:
                                exe = winreg.QueryValueEx(reg, "ExecutablePath")[0]
                            except OSError:
                                exe = str(Path(winreg.QueryValueEx(reg, "")[0]) / "python.exe")
                            candidates.append([exe])
                    except OSError:
                        pass
        except ImportError:
            pass
        for command in candidates:
            if python_version(command) == version:
                return command
    return None

def install():
    try:
        if sys.platform != "win32":
            raise RuntimeError("Esta edición requiere Windows.")
        temp = Path(tempfile.gettempdir()).resolve()
        if ROOT == temp or temp in ROOT.parents or any(".zip." in p.lower() or p.lower().endswith(".zip") for p in ROOT.parts):
            raise RuntimeError("Estás abriendo JARVIS desde un ZIP o una carpeta temporal. Cierra el instalador, pulsa Extraer todo en el ZIP y abre INSTALAR_JARVIS.pyw desde la carpeta extraída.")
        if not (ROOT / "ui.py").is_file() or not (ROOT / "JARVIS_LOCAL.pyw").is_file():
            raise RuntimeError("Faltan archivos del proyecto. Extrae todo el ZIP antes de instalar.")
        events.put(("status", "Buscando Python 3.12 o 3.11 instalado…"))
        command = find_python()
        if command is None:
            current = ".".join(map(str, sys.version_info[:3]))
            raise RuntimeError("Este instalador se abrió con Python " + current +
                               ", pero no he encontrado Python 3.12 ni 3.11. "
                               "Instala Python 3.12 desde python.org y vuelve a pulsar Instalar.")
        version = python_version(command)
        events.put(("status", "Python " + str(version) + " encontrado. Preparando entorno local…"))
        if PY.exists() and python_version([str(PY)]) not in ("3.11", "3.12"):
            raise RuntimeError("El entorno .venv-local existente usa otra versión de Python. "
                               "Renombra esa carpeta a .venv-local-anterior y vuelve a instalar.")
        if not PY.exists():
            subprocess.run([*command, "-m", "venv", str(ENV)], cwd=ROOT,
                           creationflags=subprocess.CREATE_NO_WINDOW, check=True)
        if python_version([str(PY)]) not in ("3.11", "3.12"):
            raise RuntimeError("No se pudo preparar el entorno de Python compatible.")
        # Recover an environment created without pip.
        check = subprocess.run([str(PY), "-m", "pip", "--version"], cwd=ROOT,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               creationflags=subprocess.CREATE_NO_WINDOW)
        if check.returncode:
            subprocess.run([str(PY), "-m", "ensurepip", "--upgrade"], cwd=ROOT,
                           creationflags=subprocess.CREATE_NO_WINDOW, check=True)
        events.put(("status", "Instalando interfaz y audio esenciales…"))
        with LOG.open("w", encoding="utf-8") as log:
            def step(args, check=True):
                return subprocess.run([str(PY), *args], cwd=ROOT, stdout=log,
                                      stderr=subprocess.STDOUT,
                                      creationflags=subprocess.CREATE_NO_WINDOW, check=check)
            # Local entry point does not import the cloud or browser automation stack.
            step(["-m", "pip", "install", "PyQt6", "psutil", "numpy", "sounddevice", "pillow", "pywin32"])
            events.put(("status", "Comprobando interfaz y conversación local…"))
            step(["-m", "unittest", "test_local_chat", "test_runtime10"])
            step(["-c", "import ui, sounddevice, win32com.client"])
            events.put(("status", "Instalando reconocimiento de voz opcional (Whisper)…"))
            optional = step(["-m", "pip", "install", "faster-whisper"], check=False)
            voice_ok = optional.returncode == 0 and step(["-c", "import faster_whisper"], check=False).returncode == 0
        if voice_ok:
            events.put(("done", "Interfaz y dependencias de voz instaladas. Pruebas básicas del cliente superadas."))
        else:
            events.put(("done", "Conversación escrita disponible. Whisper falló; consulta el registro para reparar la voz."))
    except subprocess.CalledProcessError:
        try:
            lines = LOG.read_text(encoding="utf-8", errors="replace").splitlines()
            errors = [line for line in lines if "ERROR:" in line or "Error:" in line]
            detail = "\n".join((errors or lines)[-5:])[-850:]
        except OSError:
            detail = "No se generó registro."
        events.put(("error", "Falló un paso de instalación.\n" + detail))
    except Exception as exc:
        events.put(("error", str(exc)))

def launch():
    if not PYW.exists():
        messagebox.showwarning("JARVIS", "Instala primero las dependencias.")
        return
    try:
        with (ROOT / "jarvis-local.log").open("a", encoding="utf-8") as log:
            subprocess.Popen([str(PYW), str(ROOT / "JARVIS_LOCAL.pyw")],
                             cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                             creationflags=subprocess.CREATE_NO_WINDOW)
        status.set("JARVIS iniciado. Ollama debe estar abierto y tener un modelo instalado.")
    except OSError as exc:
        messagebox.showerror("No se pudo iniciar", str(exc))

def prepare_ai():
    if not messagebox.askyesno("IA local gratuita","¿Preparar Ollama con WinGet si falta y descargar Qwen 2.5 3B si no está instalado? Necesita Internet y varios GB libres. Se usará solo el servicio local."):
        return
    def worker():
        try:
            from core.local_chat import installed_models
            local=Path(os.environ["LOCALAPPDATA"])
            cli=local/"Programs"/"Ollama"/"ollama.exe"
            env=dict(os.environ,OLLAMA_HOST="127.0.0.1:11434")
            def run(args):
                subprocess.run(args,env=env,check=True,timeout=2400,
                    creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                current=installed_models()
            except RuntimeError:
                current=[]
            if "qwen2.5:3b" not in current:
                if not cli.is_file():
                    events.put(("status","Preparando Ollama…"))
                    run([str(local/"Microsoft/WindowsApps/winget.exe"),"install","--exact","--id","Ollama.Ollama","--source","winget","--interactive","--no-upgrade"])
                if not cli.is_file():
                    raise RuntimeError()
                events.put(("status","Descargando el modelo local y comprobando su disponibilidad…"))
                run([str(cli),"pull","qwen2.5:3b"])
            if "qwen2.5:3b" not in installed_models():
                raise RuntimeError()
            events.put(("engine","Qwen 2.5 3B disponible en Ollama local. Selecciónalo en el HUD."))
        except Exception:
            events.put(("engine","No se detectó Qwen 3B. Comprueba WinGet, Ollama abierto, el espacio y la conexión. Puedes volver a intentarlo."))
    engine_button.configure(state="disabled")
    install_button.configure(state="disabled")
    launch_button.configure(state="disabled")
    progress.start(15)
    threading.Thread(target=worker,daemon=True).start()

def begin():
    engine_button.configure(state="disabled")
    install_button.configure(state="disabled")
    launch_button.configure(state="disabled")
    progress.start(15)
    threading.Thread(target=install, daemon=True).start()

def poll():
    try:
        while True:
            kind, msg = events.get_nowait()
            status.set(msg)
            if kind in ("done", "error","engine"):
                engine_button.configure(state="normal")
                progress.stop()
                install_button.configure(state="normal")
                launch_button.configure(state="normal" if kind == "done" or (kind=="engine" and PYW.exists()) else "disabled")
                if kind == "error":
                    messagebox.showerror("Instalación incompleta", msg + "\nConsulta instalacion-local.log si existe.")
    except queue.Empty:
        pass
    app.after(150, poll)

app = tk.Tk()
app.title("JARVIS — Instalación local")
app.geometry("620x545")
app.minsize(530,480)
panel = ttk.Frame(app, padding=24)
panel.pack(fill="both", expand=True)
ttk.Label(panel, text="JARVIS 10.0", font=("Segoe UI", 26, "bold")).pack(anchor="w")
ttk.Label(panel, text="SHADELIGHT · MARK X · Edición local experimental").pack(anchor="w", pady=(0, 15))
ttk.Label(panel, text="Instala las dependencias en una carpeta aislada. No modifica tu JARVIS anterior, no requiere permisos de administrador y no usa una API de pago. La opción de IA prepara Ollama y un modelo gratuito.", wraplength=520).pack(anchor="w", pady=(0, 12))
status = tk.StringVar(value="Python que abrió el instalador: " + ".".join(map(str, sys.version_info[:3])) + ". Se buscará una versión compatible.")
ttk.Label(panel, textvariable=status, wraplength=520).pack(anchor="w", pady=6)
progress = ttk.Progressbar(panel, mode="indeterminate")
progress.pack(fill="x", pady=8)
install_button = ttk.Button(panel, text="Instalar / reparar dependencias", command=begin)
install_button.pack(fill="x", pady=4)
launch_button = ttk.Button(panel, text="Abrir JARVIS local", command=launch, state="normal" if PYW.exists() else "disabled")
launch_button.pack(fill="x", pady=4)
engine_button=ttk.Button(panel,text="Preparar IA local · Ollama y Qwen 3B",command=prepare_ai)
engine_button.pack(fill="x",pady=4)
def open_log():
    if LOG.exists():
        os.startfile(str(LOG))
    else:
        messagebox.showinfo("Registro", "Todavía no existe el registro de instalación.")

ttk.Button(panel, text="Ver registro de instalación", command=open_log).pack(fill="x", pady=4)
ttk.Label(panel, text="Créditos: Shadelight y FatihMakes · CC BY-NC 4.0").pack(anchor="w", pady=10)
app.after(150, poll)
app.mainloop()
