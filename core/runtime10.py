"""Local routing and bounded retry for interactive chat. No network discovery."""
import hashlib
import re


def candidates(names, prompt, free, light=False):
    if free < 2.5:
        return []
    demanding=len(prompt.split())>22 or re.search(
        r'analiza|explica|compara|razona|depura|program|código|python|investiga|verifica|resuelve',prompt.casefold())
    choices=[]
    for name in set(names):
        if not isinstance(name,str) or re.search('cloud|embed|rerank|https?://',name,re.I):
            continue
        tag=re.search(r'(?<!\d)(\d+(?:\.\d+)?)b\b',name,re.I)
        if not tag:
            continue
        size=float(tag[1])
        if size<(.5 if not demanding else 3) or size*.8+1.5>free or light and size>4:
            continue
        choices.append((size,name))
    return [n for _,n in sorted(choices,reverse=bool(demanding))]


def respond(chat, names, prompt, context, progress, stopped, log):
    previous=chat.model
    emitted=False
    def output(text):
        nonlocal emitted
        emitted=True
        progress(text)
    try:
        for i,name in enumerate(names[:2]):
            if stopped():
                raise RuntimeError('Interrumpido')
            chat.model=name
            log('Motor local · '+name)
            try:
                return chat.ask(prompt,context=context,on_chunk=output,cancelled=stopped)
            except (OSError,RuntimeError,TimeoutError):
                if emitted or stopped() or i or len(names)<2:
                    raise
                log('El primer modelo falló antes de responder. Reintentando una vez.')
        raise RuntimeError('Sin modelo de tamaño conocido para esta tarea y RAM. Revisa la selección manual.')
    finally:
        chat.model=previous


def audit(name,instruction):
    if not name.strip() or any(ord(c)<32 and c not in '\n\t\r' or '\u202a'<=c<='\u202e' or '\u2066'<=c<='\u2069' for c in name+instruction):
        raise ValueError('Extensión vacía o con controles de texto ocultos.')
    return hashlib.sha256((name+'\0'+instruction).encode()).hexdigest()
