"""Opt-in updater for the personal Shadelight local edition (CC BY-NC 4.0).
Updates only application source, not the environment, configuration or models.
"""
import hashlib
import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
import urllib.request
from pathlib import Path
from tkinter import ttk, filedialog, messagebox

REPO = "ranking-2001/JARVIS"
BRANCH = "jarvis-7-local"
API = "https://api.github.com/repos/" + REPO
RAW = "https://raw.githubusercontent.com/" + REPO
FILES = (
    "JARVIS_LOCAL.pyw", "ACTUALIZAR_JARVIS.pyw", "INSTALAR_JARVIS.pyw",
    "core/local_chat.py", "core/stt.py", "core/tts.py", "ui.py",
    "test_local_chat.py", "LOCAL.md",
)
LIMIT = 8 * 1024 * 1024
events = queue.Queue()

def fetch(url, limit=LIMIT):
    req = urllib.request.Request(url, headers={"User-Agent": "JARVIS-local-updater", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise RuntimeError("Respuesta demasiado grande.")
    return data

def git_hash(data):
    return hashlib.sha1(("blob %d" % len(data)).encode() + b"\0" + data).hexdigest()

def validate_root(root):
    root = root.resolve()
    temp = Path(tempfile.gettempdir()).resolve()
    if root == temp or temp in root.parents:
        raise RuntimeError("Selecciona la carpeta extraída, no una carpeta temporal.")
    if not (root / "JARVIS_LOCAL.pyw").is_file() or not (root / "ui.py").is_file():
        raise RuntimeError("Selecciona la carpeta existente de JARVIS 7.0 (la que contiene JARVIS_LOCAL.pyw).")
    return root

def target(root, relative):
    p = root / relative
    if not p.resolve().is_relative_to(root) or p.is_symlink():
        raise RuntimeError("Ruta no segura: " + relative)
    return p

def update(root):
    try:
        root = validate_root(root)
        events.put(("status", "Consultando la rama oficial de tu copia de JARVIS…"))
        commit = json.loads(fetch(API + "/commits/" + BRANCH))
        sha = commit["sha"]
        if len(sha) != 40 or any(c not in "0123456789abcdef" for c in sha):
            raise RuntimeError("Identificador de versión inválido.")
        tree_sha = commit["commit"]["tree"]["sha"]
        tree = json.loads(fetch(API + "/git/trees/" + tree_sha + "?recursive=1"))
        if tree.get("truncated"):
            raise RuntimeError("No se pudo verificar el listado completo de archivos.")
        entries = {item["path"]: item for item in tree["tree"]}
        with tempfile.TemporaryDirectory(prefix="jarvis-update-") as stage_dir:
            stage = Path(stage_dir)
            changed = []
            for relative in FILES:
                item = entries.get(relative)
                if not item or item.get("type") != "blob" or item.get("mode") != "100644":
                    raise RuntimeError("Falta un archivo verificable: " + relative)
                dst = target(root, relative)
                if dst.is_file() and git_hash(dst.read_bytes()) == item["sha"]:
                    continue
                events.put(("status", "Descargando y verificando " + relative + "…"))
                data = fetch(RAW + "/" + sha + "/" + relative)
                if git_hash(data) != item["sha"]:
                    raise RuntimeError("La comprobación de integridad falló: " + relative)
                if relative.endswith((".py", ".pyw")):
                    compile(data, relative, "exec")
                src = stage / relative
                src.parent.mkdir(parents=True, exist_ok=True)
                src.write_bytes(data)
                changed.append(relative)
            if not changed:
                events.put(("done", "Ya tienes la última versión. No se modificó nada."))
                return
            backups = Path(tempfile.mkdtemp(prefix="version-", dir=target(root, ".jarvis-backups"))) if (root / ".jarvis-backups").is_dir() else None
            if backups is None:
                target(root, ".jarvis-backups").mkdir()
                backups = Path(tempfile.mkdtemp(prefix="version-", dir=root / ".jarvis-backups"))
            applied = []
            try:
                for relative in changed:
                    dst = target(root, relative)
                    original = backups / relative
                    existed = dst.exists()
                    if existed:
                        original.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(dst, original)
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    fd, tmp = tempfile.mkstemp(prefix=".jarvis-", dir=dst.parent)
                    os.close(fd)
                    try:
                        shutil.copyfile(stage / relative, tmp)
                        os.replace(tmp, dst)
                        applied.append((relative, existed))
                    finally:
                        if os.path.exists(tmp):
                            os.unlink(tmp)
            except Exception:
                for relative, existed in reversed(applied):
                    dst = target(root, relative)
                    if existed:
                        shutil.copy2(backups / relative, dst)
                    else:
                        dst.unlink(missing_ok=True)
                raise
            events.put(("done", "Actualización instalada: " + sha[:8] + ". Se conservan tus dependencias y configuración. Copia de seguridad en .jarvis-backups."))
    except Exception as exc:
        events.put(("error", str(exc)))

def main():
    app = tk.Tk()
    app.title("Actualizar JARVIS")
    app.geometry("590x310")
    panel = ttk.Frame(app, padding=20)
    panel.pack(fill="both", expand=True)
    ttk.Label(panel, text="JARVIS · Actualizador", font=("Segoe UI", 21, "bold")).pack(anchor="w")
    ttk.Label(panel, text="Cierra JARVIS antes de actualizar. Solo se reemplaza el código de la aplicación; no se reinstala Python, Ollama ni Whisper.", wraplength=540).pack(anchor="w", pady=8)
    folder = tk.StringVar(value=str(Path(__file__).resolve().parent))
    row = ttk.Frame(panel)
    row.pack(fill="x")
    ttk.Entry(row, textvariable=folder).pack(side="left", fill="x", expand=True)
    def choose():
        value = filedialog.askdirectory(title="Carpeta donde ya tienes JARVIS 7.0")
        if value:
            folder.set(value)
    choose_btn = ttk.Button(row, text="Elegir carpeta", command=choose)
    choose_btn.pack(side="right")
    status = tk.StringVar(value="Selecciona tu instalación actual.")
    ttk.Label(panel, textvariable=status, wraplength=540).pack(anchor="w", pady=8)
    progress = ttk.Progressbar(panel, mode="indeterminate")
    progress.pack(fill="x")
    def begin():
        try:
            root = validate_root(Path(folder.get()))
        except Exception as exc:
            messagebox.showerror("Actualizar", str(exc))
            return
        if not messagebox.askyesno("Confirmar", "¿Has cerrado JARVIS y quieres instalar los cambios de GitHub en esta carpeta?"):
            return
        update_btn.configure(state="disabled")
        open_btn.configure(state="disabled")
        choose_btn.configure(state="disabled")
        progress.start(15)
        threading.Thread(target=update, args=(root,), daemon=True).start()
    def launch():
        try:
            root = validate_root(Path(folder.get()))
            python = root / ".venv-local" / "Scripts" / "pythonw.exe"
            if not python.is_file():
                raise RuntimeError("No se encontró el entorno existente. Abre tu instalador gráfico.")
            with (root / "jarvis-local.log").open("a", encoding="utf-8") as log:
                subprocess.Popen([str(python), str(root / "JARVIS_LOCAL.pyw")], cwd=root,
                                 stdout=log, stderr=subprocess.STDOUT,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            app.destroy()
        except Exception as exc:
            messagebox.showerror("Abrir JARVIS", str(exc))
    update_btn = ttk.Button(panel, text="Buscar e instalar actualizaciones", command=begin)
    update_btn.pack(fill="x", pady=5)
    open_btn = ttk.Button(panel, text="Abrir JARVIS", command=launch)
    open_btn.pack(fill="x")
    def poll():
        try:
            while True:
                kind, msg = events.get_nowait()
                status.set(msg)
                if kind in ("done", "error"):
                    progress.stop()
                    update_btn.configure(state="normal")
                    open_btn.configure(state="normal")
                    choose_btn.configure(state="normal")
                    if kind == "error":
                        messagebox.showerror("Actualización", msg)
        except queue.Empty:
            pass
        app.after(150, poll)
    app.after(150, poll)
    app.mainloop()

if __name__ == "__main__":
    main()
