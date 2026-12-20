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
import msvcrt
import urllib.request
from pathlib import Path
from tkinter import ttk, filedialog, messagebox

REPO = "ranking-2001/JARVIS"
BRANCH = "development/jarvis-11"
API = "https://api.github.com/repos/" + REPO
RAW = "https://raw.githubusercontent.com/" + REPO
FILES = (
    "JARVIS_LOCAL.pyw", "ACTUALIZAR_JARVIS.pyw", "INSTALAR_JARVIS.pyw",
    "core/local_chat.py", "core/runtime10.py", "core/reactor_pro.py", "test_runtime10.py", "core/stt.py", "core/tts.py", "ui.py",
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

def require_green_ci(sha):
    """Only apply a branch head whose public CI completed successfully."""
    url=API+"/actions/runs?head_sha="+sha+"&event=push&per_page=20"
    try:
        runs=json.loads(fetch(url)).get("workflow_runs",[])
    except Exception as exc:
        raise RuntimeError("No se pudo verificar el estado de las pruebas de GitHub. No se aplicará código sin verificar.") from exc
    matching=[r for r in runs if r.get("head_sha")==sha and r.get("name")=="JARVIS local checks"]
    if not any(r.get("status")=="completed" and r.get("conclusion")=="success" for r in matching):
        raise RuntimeError("Esta revisión todavía no tiene las comprobaciones de GitHub superadas. Se conserva tu instalación.")

def git_hash(data):
    return hashlib.sha1(("blob %d" % len(data)).encode() + b"\0" + data).hexdigest()

def validate_root(root):
    root = root.resolve()
    temp = Path(tempfile.gettempdir()).resolve()
    if root == temp or temp in root.parents:
        raise RuntimeError("Selecciona la carpeta extraída, no una carpeta temporal.")
    if not (root/"core/runtime10.py").is_file() or not (root / "JARVIS_LOCAL.pyw").is_file() or not (root / "ui.py").is_file():
        raise RuntimeError("Selecciona la carpeta existente de JARVIS local 10/11 (la que contiene JARVIS_LOCAL.pyw).")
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
            events.put(("status", "Verificando pruebas publicadas en GitHub…"))
            require_green_ci(sha)
            # Verify the exact incoming core and tests before replacing anything.
            exe = root / ".venv-local" / "Scripts" / "python.exe"
            if not exe.is_file():
                raise RuntimeError("No se encontró el Python de la instalación existente.")
            for relative in ("core/local_chat.py", "core/runtime10.py", "core/reactor_pro.py", "test_runtime10.py", "test_local_chat.py"):
                src = stage / relative
                if not src.is_file():
                    src.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(target(root, relative), src)
                if git_hash(src.read_bytes()) != entries[relative]["sha"]:
                    raise RuntimeError("No coincide el código que se va a probar.")
            events.put(("status", "Ejecutando pruebas del motor antes de instalar…"))
            result = subprocess.run([str(exe), "-m", "unittest", "-v", "test_local_chat", "test_runtime10"],
                cwd=stage, capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=60, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            if result.returncode:
                raise RuntimeError("Pruebas fallidas; no se ha modificado la instalación.\n"+(result.stderr or result.stdout)[-1400:])
            events.put(("status", "Pruebas del motor superadas. Aplicando cambios…"))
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


BG = '#0b1019'
PANEL = '#131d2b'
EDGE = '#293a50'
FG = '#edf5ff'
MUTED = '#9bacc2'
CYAN = '#68e0ee'

# Labels are also stable identifiers consumed by Manager.controls().
GROUPS = (
    ('01  /  CONVERSACIÓN', 'Abre el asistente de Shadelight.', (
        ('Abrir JARVIS (Qt)', 'qt'),)),
    ('02  /  VOZ Y ACTIVACIÓN', 'La conversación y la prueba de voz están en JARVIS.', (
        ('Abrir ajustes de voz', 'voice'),)),
    ('03  /  SISTEMA Y MANTENIMIENTO', 'Actualizaciones, diagnóstico y herramientas locales.', (
        ('Buscar actualizaciones', 'update'), ('Ver diagnóstico', 'log'),
        ('Copias del programa', 'copies'), ('Reiniciar centro', 'restart'),
        ('Reparar JARVIS', 'repair'), ('Cambiar carpeta de JARVIS', 'choose'), ('Inicio con Windows (opcional)', 'startup'), ('Crear acceso directo', 'shortcut'))),
)


def build_center(manager, root, *, version, startup_enabled):
    root.title('JARVIS · Centro de control '+version)
    width = min(780, max(500, root.winfo_screenwidth()-60))
    height = min(850, max(450, root.winfo_screenheight()-100))
    root.geometry(f'{width}x{height}')
    root.minsize(480, 420)
    root.configure(bg=BG)
    style = ttk.Style(root)
    if 'clam' in style.theme_names():
        style.theme_use('clam')
    style.configure('J6.TButton', background='#1c2a3c', foreground=FG, bordercolor=EDGE,
                    lightcolor=EDGE, darkcolor=EDGE, focuscolor=CYAN, padding=(12,10),
                    font=('Segoe UI',10), anchor='center')
    style.map('J6.TButton', background=[('disabled','#141d29'),('pressed','#30485e'),('active','#26394d')],
              foreground=[('disabled','#73849a')])
    style.configure('J6.Primary.TButton', background=CYAN, foreground='#071923',
                    bordercolor=CYAN, lightcolor=CYAN, darkcolor=CYAN, focuscolor='#ffffff',
                    font=('Segoe UI',12,'bold'), padding=(14,13))
    style.map('J6.Primary.TButton', background=[('disabled','#24384b'),('pressed','#43b8c5'),('active','#99f0f5')],
              foreground=[('disabled',MUTED)])
    style.configure('J6.TCheckbutton', background=PANEL, foreground=FG, padding=(2,6),
                    font=('Segoe UI',10), focuscolor=CYAN, indicatorcolor=BG)
    style.map('J6.TCheckbutton', background=[('active',PANEL)],
              foreground=[('active',CYAN)], indicatorcolor=[('selected',CYAN)])
    style.configure('J6.Vertical.TScrollbar', background='#26394d', troughcolor=BG,
                    bordercolor=BG, arrowcolor=FG, lightcolor='#26394d', darkcolor='#26394d')

    manager.buttons = {}
    def label(parent, text='', *, size=10, color=FG, bg=PANEL, bold=False, **kwargs):
        return tk.Label(parent, text=text, bg=bg, fg=color, anchor='w', justify='left',
                        font=('Segoe UI',size,'bold' if bold else 'normal'), **kwargs)
    def button(parent, name, fn, primary=False):
        item = ttk.Button(parent, text=name, command=fn, style='J6.Primary.TButton' if primary else 'J6.TButton')
        manager.buttons[name] = item
        return item
    def card(parent):
        return tk.Frame(parent, bg=PANEL, padx=16, pady=14, highlightthickness=1, highlightbackground=EDGE)

    header = tk.Frame(root,bg=BG,padx=22,pady=14)
    header.pack(fill='x')
    icon = tk.Canvas(header,width=58,height=58,bg=BG,highlightthickness=0)
    icon.pack(side='left',padx=(0,12))
    icon.create_oval(5,5,53,53,outline=EDGE,width=2)
    icon.create_arc(5,5,53,53,start=24,extent=119,style='arc',outline=CYAN,width=3)
    icon.create_arc(5,5,53,53,start=205,extent=88,style='arc',outline=CYAN,width=3)
    icon.create_oval(16,16,42,42,outline=CYAN,width=1)
    icon.create_polygon(29,20,37,35,21,35,outline=CYAN,fill='#254d5b',width=2)
    title = tk.Frame(header,bg=BG)
    title.pack(side='left',fill='x',expand=True)
    label(title,'J.A.R.V.I.S.',size=24,bold=True,bg=BG).pack(fill='x')
    label(title,'CENTRO DE CONTROL  /  '+version,size=9,color=MUTED,bg=BG).pack(fill='x')

    status = tk.Frame(root,bg='#102432',padx=14,pady=9,highlightthickness=1,highlightbackground='#295361')
    status.pack(fill='x',padx=22,pady=(0,10))
    label(status,'ESTADO ACTUAL',color=CYAN,bg='#102432',size=9,bold=True).pack(anchor='w')
    status_text = label(status,textvariable=manager.status,bg='#102432',size=11,wraplength=max(260,width-100))
    status_text.pack(fill='x',pady=(3,0))
    status.bind('<Configure>',lambda e:status_text.configure(wraplength=max(200,e.width-36)))

    viewport = tk.Frame(root,bg=BG)
    viewport.pack(fill='both',expand=True,padx=(22,12))
    canvas = tk.Canvas(viewport,bg=BG,highlightthickness=0)
    scroll = ttk.Scrollbar(viewport,orient='vertical',command=canvas.yview,style='J6.Vertical.TScrollbar')
    scroll.pack(side='right',fill='y')
    canvas.configure(yscrollcommand=scroll.set)
    canvas.pack(side='left',fill='both',expand=True)
    body = tk.Frame(canvas,bg=BG)
    window = canvas.create_window((0,0),window=body,anchor='nw')
    body.bind('<Configure>',lambda _:canvas.configure(scrollregion=canvas.bbox('all')))
    canvas.bind('<Configure>',lambda e:canvas.itemconfigure(window,width=e.width))
    def wheel(event):
        delta = event.delta if hasattr(event,'delta') else 0
        steps = -int(delta/120) if delta else (-1 if event.num==4 else 1)
        if steps:
            canvas.yview_scroll(steps,'units')
    root.bind('<MouseWheel>',wheel,add='+')
    root.bind('<Button-4>',wheel,add='+')
    root.bind('<Button-5>',wheel,add='+')
    # Tab navigation should reveal the focused button even if it is below the fold.
    def reveal(event):
        widget = event.widget
        if widget.winfo_toplevel() != root or widget not in focusable:
            return
        top = widget.winfo_rooty()-canvas.winfo_rooty()+canvas.canvasy(0)
        bottom = top+widget.winfo_height()
        total = max(body.winfo_height(),1)
        if top < canvas.canvasy(0):
            canvas.yview_moveto(max(0,(top-8)/total))
        elif bottom > canvas.canvasy(canvas.winfo_height()):
            canvas.yview_moveto(max(0,(bottom-canvas.winfo_height()+8)/total))
    focusable = []
    root.bind('<FocusIn>',reveal,add='+')

    hero = card(body)
    hero.pack(fill='x',pady=(0,10))
    label(hero,'EDICIÓN LOCAL  /  11.0',size=10,color=CYAN,bold=True).pack(fill='x')
    label(hero,'Tu asistente, en evolución',size=19,bold=True).pack(fill='x',pady=(4,3))
    desc = label(hero,'Abre JARVIS 11 con la interfaz de Shadelight. Se conserva tu instalación anterior.',color=MUTED,wraplength=560)
    desc.pack(fill='x',pady=(0,12))
    hero.bind('<Configure>',lambda e:desc.configure(wraplength=max(220,e.width-36)))
    button(hero,'Abrir JARVIS 11',manager.launch,True).pack(fill='x')
    for heading, hint, actions in GROUPS:
        group=card(body)
        group.pack(fill='x',pady=(0,10))
        label(group,heading,color=CYAN,bold=True).pack(fill='x')
        label(group,hint,color=MUTED,size=9).pack(fill='x',pady=(4,9))
        grid=tk.Frame(group,bg=PANEL)
        grid.pack(fill='x')
        for col in (0,1):
            grid.columnconfigure(col,weight=1,uniform='actions')
        for i,(name,action) in enumerate(actions):
            if action=='webview':
                fn=lambda:manager.launch(False)
            elif action=='qt':
                fn=manager.launch
            else:
                fn=getattr(manager,action)
            button(grid,name,fn).grid(row=i//2,column=i%2,sticky='nsew',padx=3,pady=3)
    button(body,'Salir de JARVIS',manager.close).pack(fill='x',pady=(0,14))
    focusable.extend(manager.buttons.values())
    footer=tk.Frame(root,bg=BG,padx=22,pady=9)
    footer.pack(fill='x',side='bottom')
    label(footer,'LOCAL  /  PERMISOS VISIBLES  /  SIN CUOTAS NUEVAS',size=9,color=MUTED,bg=BG).pack(fill='x')
    return canvas



# Adaptation of the earlier JARVIS desktop center to the ZIP installation.
# The same visible center is used for launch, updates, backups and restart.
PREF = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "JarvisShadelight10" / "installation.json"

def installed_root():
    here = Path(__file__).resolve().parent
    try:
        return validate_root(here)
    except Exception:
        pass
    try:
        return validate_root(Path(json.loads(PREF.read_text(encoding="utf-8"))["root"]))
    except Exception:
        pass
    candidates = []
    for base in (Path.home() / "Downloads", Path.home() / "Desktop"):
        try:
            for folder in base.glob("JARVIS*"):
                for option in (folder, *folder.glob("JARVIS*")):
                    try:
                        option = validate_root(option)
                        if (option / ".venv-local" / "Scripts" / "pythonw.exe").is_file() and option not in candidates:
                            candidates.append(option)
                    except Exception:
                        continue
        except OSError:
            pass
    return candidates[0] if len(candidates) == 1 else None

class Manager:
    def __init__(self, root):
        self.root = root
        self.folder = installed_root()
        self.proc = None
        self.updating = False
        self.status = tk.StringVar(value="Preparado · Micrófono apagado")
        build_center(self, root, version="11.0 · LOCAL", startup_enabled=lambda: False)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.controls()
        self.root.after(150, self.poll)
        if self.folder is None:
            self.root.after(100, self.choose)
        else:
            self.remember()
            self.status.set("Preparado · " + str(self.folder))

    def remember(self):
        try:
            PREF.parent.mkdir(parents=True, exist_ok=True)
            PREF.write_text(json.dumps({"root": str(self.folder)}), encoding="utf-8")
        except OSError:
            pass

    def choose(self):
        if self.updating or self.proc:
            return
        value = filedialog.askdirectory(title="Elige la carpeta de JARVIS local (10/11) que ya tienes instalada")
        if not value:
            return
        try:
            self.folder = validate_root(Path(value))
            self.remember()
            self.status.set("Instalación vinculada · " + str(self.folder))
        except Exception as exc:
            messagebox.showerror("JARVIS", str(exc))

    def controls(self):
        busy = self.proc is not None or self.updating
        for name, button in self.buttons.items():
            button.configure(state="normal" if not busy or name in ("Ver diagnóstico",) else "disabled")

    def ready(self):
        if self.folder is None:
            self.choose()
        if self.folder is None:
            return False
        return True

    def launch(self):
        if self.proc or self.updating or not self.ready():
            return
        exe = self.folder / ".venv-local" / "Scripts" / "pythonw.exe"
        if not exe.is_file():
            messagebox.showinfo("JARVIS", "No se encontró el entorno existente. Usa Reparar JARVIS si es necesario.")
            return
        try:
            with (self.folder / "jarvis-local.log").open("a", encoding="utf-8") as log:
                self.proc = subprocess.Popen([str(exe), str(self.folder / "JARVIS_LOCAL.pyw")],
                    cwd=self.folder, stdout=log, stderr=subprocess.STDOUT,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self.status.set("JARVIS abierto · Voz disponible desde el HUD")
            self.controls()
        except OSError as exc:
            messagebox.showerror("JARVIS", str(exc))

    def voice(self):
        self.launch()
        if self.proc:
            self.status.set("Pulsa Probar voz en la ventana de JARVIS.")

    def update(self):
        if self.proc or self.updating or not self.ready():
            return
        if not messagebox.askyesno("Actualizaciones de GitHub",
            "Cierra cualquier ventana de JARVIS. ¿Buscar y aplicar los cambios del repositorio, conservando tus dependencias y una copia de seguridad?"):
            return
        self.updating = True
        self.controls()
        self.status.set("Buscando actualizaciones…")
        threading.Thread(target=update, args=(self.folder,), daemon=True).start()

    def poll(self):
        try:
            while True:
                kind, msg = events.get_nowait()
                self.status.set(msg)
                if kind in ("done", "error"):
                    self.updating = False
                    self.controls()
                    if kind == "error":
                        messagebox.showerror("No se aplicó la actualización", msg)
                    elif msg.startswith("Actualización instalada:"):
                        self.status.set("Actualizado · Reiniciando el centro de control")
                        self.root.after(300, self.restart)
        except queue.Empty:
            pass
        if self.proc is not None and self.proc.poll() is not None:
            code = self.proc.returncode
            self.proc = None
            self.status.set("Preparado · JARVIS cerrado" if code == 0 else "JARVIS terminó con un error. Consulta Ver diagnóstico.")
            self.controls()
        self.root.after(150, self.poll)

    def log(self):
        if not self.ready():
            return
        items = []
        for name in ("jarvis-local.log", "instalacion-local.log"):
            path = self.folder / name
            if path.is_file():
                items.append(name + "\n" + path.read_text(encoding="utf-8", errors="replace")[-14000:])
        w = tk.Toplevel(self.root)
        w.title("Diagnóstico local")
        w.geometry("700x420")
        box = tk.Text(w, wrap="word")
        box.pack(fill="both", expand=True)
        box.insert("1.0", "\n\n".join(items) or "No hay registros todavía.")
        box.configure(state="disabled")

    def copies(self):
        if not self.ready():
            return
        folder = self.folder / ".jarvis-backups"
        if folder.is_dir():
            os.startfile(str(folder))
        else:
            messagebox.showinfo("Copias", "Se creará una copia antes de aplicar cambios.")

    def shortcut(self):
        if self.updating or self.proc or not self.ready():
            return
        python=self.folder/".venv-local"/"Scripts"/"python.exe"
        pythonw=self.folder/".venv-local"/"Scripts"/"pythonw.exe"
        script=self.folder/"ACTUALIZAR_JARVIS.pyw"
        if not python.is_file() or not pythonw.is_file() or not script.is_file():
            messagebox.showwarning("Acceso directo","No se encontró la instalación completa.")
            return
        if not messagebox.askyesno("Acceso directo","¿Crear un acceso a este centro de control en tu escritorio? No sustituye otros accesos de JARVIS."):
            return
        code=(
            "import sys, subprocess; from pathlib import Path; import win32com.client; "
            "shell=win32com.client.Dispatch('WScript.Shell'); "
            "path=Path(shell.SpecialFolders('Desktop'))/'JARVIS 11 - Centro de control.lnk'; "
            "assert not path.exists(), 'Ya existe el acceso directo'; "
            "link=shell.CreateShortcut(str(path)); link.TargetPath=sys.argv[1]; "
            "link.Arguments=subprocess.list2cmdline([sys.argv[2]]); "
            "link.WorkingDirectory=sys.argv[3]; link.Description='Centro local de JARVIS'; "
            "link.Save(); print(str(path))")
        try:
            result=subprocess.run([str(python),"-c",code,str(pythonw),str(script),str(self.folder)],capture_output=True,text=True,timeout=15,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            if result.returncode:
                raise RuntimeError((result.stderr or "No se pudo crear el acceso")[-400:])
            self.status.set("Acceso directo creado en el escritorio.")
        except Exception as exc:
            messagebox.showerror("Acceso directo",str(exc))

    def startup(self):
        if self.updating or self.proc or not self.ready():
            return
        import winreg
        key_path=r"Software\Microsoft\Windows\CurrentVersion\Run"
        name="JarvisShadelight10Center"
        exe=self.folder/".venv-local"/"Scripts"/"pythonw.exe"
        script=self.folder/"ACTUALIZAR_JARVIS.pyw"
        if not exe.is_file() or not script.is_file():
            messagebox.showwarning("Inicio","Primero completa la actualización de la instalación.")
            return
        try:
            with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,key_path,0,winreg.KEY_QUERY_VALUE|winreg.KEY_SET_VALUE) as key:
                try:
                    winreg.QueryValueEx(key,name)
                    enabled=True
                except FileNotFoundError:
                    enabled=False
                if enabled:
                    if messagebox.askyesno("Inicio con Windows","¿Desactivar el inicio automático del centro de JARVIS?"):
                        winreg.DeleteValue(key,name)
                        self.status.set("Inicio automático desactivado.")
                elif messagebox.askyesno("Inicio con Windows","¿Abrir el centro de JARVIS al iniciar tu sesión de Windows? El micrófono permanecerá apagado."):
                    winreg.SetValueEx(key,name,0,winreg.REG_SZ,subprocess.list2cmdline([str(exe),str(script)]))
                    self.status.set("Inicio automático del centro activado.")
        except OSError as exc:
            messagebox.showerror("Inicio con Windows",str(exc))

    def repair(self):
        if self.proc or self.updating or not self.ready():
            return
        if not messagebox.askyesno("Reparar", "¿Abrir el instalador gráfico? Solo es necesario si faltan dependencias."):
            return
        try:
            self.proc = subprocess.Popen([sys.executable, str(self.folder / "INSTALAR_JARVIS.pyw")], cwd=self.folder,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self.controls()
        except OSError as exc:
            messagebox.showerror("JARVIS", str(exc))

    def restart(self):
        if self.proc or self.updating or not self.ready():
            return
        path = self.folder / "ACTUALIZAR_JARVIS.pyw"
        if not path.is_file():
            path = Path(__file__).resolve()
        try:
            self.remember()
            subprocess.Popen([sys.executable, str(path)], cwd=self.folder,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self.root.destroy()
        except OSError as exc:
            messagebox.showerror("JARVIS", str(exc))

    def close(self):
        if self.proc or self.updating:
            messagebox.showinfo("JARVIS", "Cierra la conversación y termina la actualización antes de salir.")
            return
        self.root.destroy()

def main():
    root = tk.Tk()
    Manager(root)
    root.mainloop()

if __name__ == "__main__":
    main()
