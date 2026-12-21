"""Authenticated reachability agent or single-target Wake relay. Python 3, stdlib."""
import argparse, base64, hashlib, hmac, ipaddress, re, secrets, socket, time

def private(s):
    ip=ipaddress.IPv4Address(s)
    if not any(ip in ipaddress.ip_network(n) for n in ('10.0.0.0/8','192.168.0.0/16','172.16.0.0/12','100.64.0.0/10')):
        raise ValueError('Se requiere IPv4 privada o VPN')
    return str(ip)

def normalize(mac):
    mac=mac.replace('-','').replace(':','').upper()
    if not re.fullmatch('[A-F0-9]{12}',mac) or not int(mac,16) or int(mac[:2],16)&1:
        raise ValueError('MAC no válida')
    return mac

def packet(mac):
    return b'\xff'*6+bytes.fromhex(normalize(mac))*16

class Agent:
    def __init__(self,key,mac,send=None):
        if not re.fullmatch('[a-f0-9]{64}',key): raise ValueError('Clave no válida')
        self.key=key.encode()
        self.mac=normalize(mac)
        self.send=send
        self.pending={}
        self.last=-100

    def sign(self,msg):
        return base64.b64encode(hmac.digest(self.key,msg,hashlib.sha256))

    def handle(self,data,peer):
        msg,_,sig=data.rpartition(b' ')
        if not hmac.compare_digest(sig,self.sign(msg)): return
        parts=msg.decode('ascii').split(' ')
        if len(parts) not in (3,4) or parts[2]!=self.mac or not re.fullmatch('[A-Za-z0-9+/]{22}==',parts[1]): return
        now=time.monotonic()
        self.pending={k:v for k,v in self.pending.items() if v>now}
        if parts[0]=='hello' and len(parts)==3 and len(self.pending)<64:
            ticket=' '.join(parts[1:])+' '+secrets.token_hex(16)
            self.pending[peer,ticket]=now+8
            result='nonce'
        else:
            ticket=' '.join(parts[1:])
            if not self.pending.pop((peer,ticket),None): return
            if parts[0]=='status' and self.send is None: result='online'
            elif parts[0]=='wake' and self.send and now-self.last>=10:
                self.send(packet(self.mac))
                self.last=now
                result='sent'
            else: return
        out=(result+' '+ticket).encode()
        return out+b' '+self.sign(out)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--bind',type=private,required=True)
    p.add_argument('--mac',required=True)
    p.add_argument('--relay-lan',help='Solo en el intermediario, dirección local con prefijo, p. ej. 192.168.1.3/24')
    a=p.parse_args()
    import getpass
    key=getpass.getpass('Clave privada de 64 caracteres (vacío para crearla): ').strip()
    if not key:
        key=secrets.token_hex(32)
        print('Clave de este agente, solo para tu móvil:',key)
    if a.relay_lan:
        lan=ipaddress.IPv4Interface(a.relay_lan)
        private(lan.ip)
        if not 8<=lan.network.prefixlen<=30: p.error('Prefijo no válido')
        private(lan.network.broadcast_address)
    def send(data):
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as w:
            w.setsockopt(socket.SOL_SOCKET,socket.SO_BROADCAST,1)
            w.bind((str(lan.ip),0))
            w.sendto(data,(str(lan.network.broadcast_address),9))
    agent=Agent(key,a.mac,send if a.relay_lan else None)
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.bind((a.bind,39451 if a.relay_lan else 39450))
        print('JARVIS ·',s.getsockname(), '· Ctrl+C para detener')
        while True:
            try:
                data,peer=s.recvfrom(512)
                private(peer[0])
                reply=agent.handle(data,peer)
                if reply: s.sendto(reply,peer)
            except (OSError,ValueError): continue

if __name__=='__main__': main()
