import socket, threading, subprocess, tempfile
from pathlib import Path
from jarvis_power import Agent, packet

key='e'*64
mac='021020304050'
sent=[]
host='127.0.0.1'
def serve(agent,port):
    s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    s.bind((host,port))
    s.settimeout(8)
    def run():
        with s:
            for _ in range(2):
                msg,peer=s.recvfrom(512)
                reply=agent.handle(msg,peer)
                assert reply
                s.sendto(reply,peer)
                if port==39451:
                    assert not agent.handle(msg+b'!',peer)
                    if msg.startswith(b'wake '): assert not agent.handle(msg,peer)
    t=threading.Thread(target=run,daemon=True)
    t.start()
    return t

if __name__=='__main__':
    here=Path(__file__).resolve().parent
    src=here.parent/'app/src/call/java/es/azulones/jarvismobile/Wake.java'
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['java','com.sun.tools.javac.Main','-d',d,str(src if src.exists() else here/'Wake.java'),str(here/'TestWake.java')],check=True)
        ts=[serve(Agent(key,mac),39450),serve(Agent(key,mac,sent.append),39451)]
        subprocess.run(['java','-ea','-cp',d,'es.azulones.jarvismobile.TestWake',host],check=True)
        for t in ts: t.join()
        assert sent==[packet(mac)]
        print('OK single dispatch, modified requests and replay rejected')
