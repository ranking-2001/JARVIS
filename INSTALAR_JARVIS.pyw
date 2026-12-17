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
import venv

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".venv-local"
PY = ENV / "Scripts" / "python.exe"
PYW = ENV / "Scripts" / "pythonw.exe"
LOG = ROOT / "instalacion-local.log"
events = queue.Queue()

def install():
    try:
        if sys.platform != "win32" or sys.version_info[:2] not in ((3, 11), (3, 12)):
            raise RuntimeError("Necesitas Windows y Python 3.11 o 3.12.")
        events.put(("status", "Creando entorno local de Python…"))
        if not PY.exists():
            venv.EnvBuilder(with_pip=True).create(ENV)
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
app.geometry("580x365")
app.resizable(False, False)
panel = ttk.Frame(app, padding=24)
panel.pack(fill="both", expand=True)
ttk.Label(panel, text="JARVIS 7.0", font=("Segoe UI", 26, "bold")).pack(anchor="w")
ttk.Label(panel, text="SHADELIGHT · MARK IX · Edición local experimental").pack(anchor="w", pady=(0, 15))
ttk.Label(panel, text="Instala las dependencias en una carpeta aislada. No modifica tu JARVIS anterior, no requiere permisos de administrador y no usa una API de pago. Debes tener Ollama y un modelo local instalados.", wraplength=520).pack(anchor="w", pady=(0, 12))
status = tk.StringVar(value="Listo para instalar.")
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
