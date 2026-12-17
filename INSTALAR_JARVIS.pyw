"""Graphical Windows installer for the experimental local edition.
Installs only into .venv-local next to this file; no administrator privileges.
"""
import os
import queue
import subprocess
import sys
import threading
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
        events.put(("status", "Instalando dependencias. Se necesita conexión a Internet…"))
        with LOG.open("w", encoding="utf-8") as log:
            subprocess.run([str(PY), "-m", "pip", "install", "-r",
                            str(ROOT / "requirements.txt"), "faster-whisper"],
                           cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                           creationflags=subprocess.CREATE_NO_WINDOW, check=True)
            events.put(("status", "Comprobando importaciones y cliente local…"))
            subprocess.run([str(PY), "-m", "unittest", "test_local_chat"],
                           cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                           creationflags=subprocess.CREATE_NO_WINDOW, check=True)
            subprocess.run([str(PY), "-c", "import ui, sounddevice, faster_whisper, win32com.client"],
                           cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                           creationflags=subprocess.CREATE_NO_WINDOW, check=True)
        events.put(("done", "Dependencias instaladas y pruebas básicas superadas."))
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

def begin():
    install_button.configure(state="disabled")
    launch_button.configure(state="disabled")
    progress.start(15)
    threading.Thread(target=install, daemon=True).start()

def poll():
    try:
        while True:
            kind, msg = events.get_nowait()
            status.set(msg)
            if kind in ("done", "error"):
                progress.stop()
                install_button.configure(state="normal")
                launch_button.configure(state="normal" if kind == "done" else "disabled")
                if kind == "error":
                    messagebox.showerror("Instalación incompleta", msg + "\nConsulta instalacion-local.log si existe.")
    except queue.Empty:
        pass
    app.after(150, poll)

app = tk.Tk()
app.title("JARVIS — Instalación local")
app.geometry("580x415")
app.resizable(False, False)
panel = ttk.Frame(app, padding=24)
panel.pack(fill="both", expand=True)
ttk.Label(panel, text="JARVIS 7.0", font=("Segoe UI", 26, "bold")).pack(anchor="w")
ttk.Label(panel, text="SHADELIGHT · MARK IX · Edición local experimental").pack(anchor="w", pady=(0, 15))
ttk.Label(panel, text="Instala las dependencias en una carpeta aislada. No modifica tu JARVIS anterior, no requiere permisos de administrador y no usa una API de pago. Debes tener Ollama y un modelo local instalados.", wraplength=520).pack(anchor="w", pady=(0, 12))
status = tk.StringVar(value="Python que abrió el instalador: " + ".".join(map(str, sys.version_info[:3])) + ". Se buscará una versión compatible.")
ttk.Label(panel, textvariable=status, wraplength=520).pack(anchor="w", pady=6)
progress = ttk.Progressbar(panel, mode="indeterminate")
progress.pack(fill="x", pady=8)
install_button = ttk.Button(panel, text="Instalar / reparar dependencias", command=begin)
install_button.pack(fill="x", pady=4)
launch_button = ttk.Button(panel, text="Abrir JARVIS local", command=launch, state="normal" if PYW.exists() else "disabled")
launch_button.pack(fill="x", pady=4)
ttk.Label(panel, text="Créditos: Shadelight y FatihMakes · CC BY-NC 4.0").pack(anchor="w", pady=10)
app.after(150, poll)
app.mainloop()
