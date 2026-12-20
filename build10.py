"""Build the local Windows package from a fixed allowlist."""
import hashlib
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parent
FILES="""LICENSE NOTICE.md LOCAL.md VERSION config/jarvis.ico config/__init__.py
core/__init__.py core/version.py core/tray.py core/stt.py core/tts.py core/hotkeys.py
core/local_chat.py core/runtime10.py core/reactor_pro.py core/dictation.py memory/config_manager.py memory/__init__.py
ui.py JARVIS_LOCAL.pyw INSTALAR_JARVIS.pyw ACTUALIZAR_JARVIS.pyw test_local_chat.py test_runtime10.py""".split()


def build():
    dest=ROOT/'entrega'
    dest.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        stage=Path(work)
        target=stage/'JARVIS11-Setup.exe'
        install=[]
        remove=[]
        for filename in FILES:
            path=ROOT/filename
            if path.resolve()!=path or not path.is_file():
                raise ValueError(filename)
            if path.suffix in ('.py','.pyw'):
                compile(path.read_bytes(),filename,'exec')
            relative=filename.replace('/','\\')
            folder='' if path.parent==ROOT else '\\'+path.parent.name
            install.extend([f'SetOutPath "$INSTDIR{folder}"', f'File "{path}"'])
            remove.append(f'Delete "$INSTDIR\\{relative}"')
        for action,lines in [('install',install),('remove',remove)]:
            (stage/(action+'.nsh')).write_text('\n'.join(lines)+'\n',encoding='utf-8')
        subprocess.run(['makensis','-V2','-DSTAGE='+str(stage),'-DOUTPUT='+str(target),str(ROOT/'packaging/setup.nsi')],check=True)
        data=target.read_bytes()
        (dest/target.name).write_bytes(data)
        (dest/'SHA256SUMS.txt').write_text(hashlib.sha256(data).hexdigest()+'  '+target.name+'\n',encoding='ascii')

if __name__=='__main__':
    build()
