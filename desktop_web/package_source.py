"""Build the minimal desktop distribution from reviewed local sources."""
import ast
import shutil
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out = root / 'package'
app = out / 'desktop_web'
core = out / 'core'
app.mkdir(parents=True,exist_ok=False)
core.mkdir()
for name in 'app.js incoming.js phone.js calls.js calls.py guest.html index.html ui.css server.py README.md'.split():
    shutil.copyfile(root/'desktop_web'/name,app/name)
shutil.copyfile(root/'NOTICE.md',out/'NOTICE.md')
(core/'__init__.py').write_text('',encoding='utf8')
source=(root/'core/local_chat.py').read_text(encoding='utf8')
tree=ast.parse(source)
names={'installed_models','LocalChat','visible_answer','bounded_history','clean_turns'}
selected=[node for node in tree.body if getattr(node,'name',None) in names or
          isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SYSTEM' for t in node.targets)]
assert len(selected)==len(names)+1
parts=[ast.get_docstring(tree,clean=False),'import json, re, threading, urllib.request, urllib.error']
parts[0]='"""'+parts[0]+'"""'
parts.extend(ast.get_source_segment(source,node) for node in selected)
(core/'local_chat.py').write_text('\n\n'.join(parts)+'\n',encoding='utf8')
for f in out.rglob("*.py"):
    for n in ast.walk(ast.parse(f.read_text(encoding='utf8'))):
        if isinstance(n,ast.Import):
            assert not any(a.name in {'subprocess','ctypes','winreg'} for a in n.names)
        if isinstance(n,ast.Call):
            assert getattr(n.func,'id','') not in {'eval','exec','compile'}
            assert getattr(n.func,'attr','') not in {'system','popen','Popen','startfile'}
print('Source package checked')
