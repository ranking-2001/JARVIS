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


class EchoFilter:
    """Short playback-only delay line. Estimate lag and gain against the microphone."""
    def __init__(self):
        import threading
        self.lock=threading.Lock()
        self.reset()

    def reset(self):
        with self.lock:
            self.samples=None
            self.stamp=0

    def play(self,block,rate):
        import numpy as np
        import time
        if not len(block):
            return
        y=np.interp(np.arange(0,len(block),rate/16000),np.arange(len(block)),block).astype('f')
        with self.lock:
            self.samples=y if self.samples is None else np.concatenate((self.samples,y))[-9600:]
            self.stamp=time.monotonic()

    def clean(self,block):
        import numpy as np
        import time
        with self.lock:
            ref=self.samples
            if ref is None or len(ref)<len(block) or time.monotonic()-self.stamp>.6:
                return block
        power=float(block@block)
        if power<1e-6:
            return block
        dots=np.correlate(ref,block,'valid')
        prefix=np.cumsum(np.r_[0.,ref*ref],dtype=float)
        energy=prefix[len(block):]-prefix[:-len(block)]
        score=dots**2/(power*energy+1e-9)
        i=int(score.argmax())
        if score[i]<.42 or energy[i]<1e-5:
            return block
        gain=float(np.clip(dots[i]/energy[i],-2,2))
        return (block-gain*ref[i:i+len(block)]).astype('f')


def speech_positions(samples,stride=1024):
    """Advance the articulation cursor on voiced audio, holding during pauses."""
    import numpy as np
    if not len(samples):
        return []
    energy=np.sqrt(np.add.reduceat(samples*samples,np.arange(0,len(samples),stride))/stride)
    active=energy>max(.002,float(energy.max())*.04)
    times=np.cumsum(active)
    return [(int(t)-1)/max(1,int(times[-1])) if on else None for t,on in zip(times,active)]
