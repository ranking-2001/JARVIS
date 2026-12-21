"""Integration checks using an isolated loopback fixture and optionally real Ollama."""
import json
import os
import shutil
import threading
import time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import server

calls=[]
class Fixture(BaseHTTPRequestHandler):
    def respond(self,obj):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(obj).encode())
    def do_GET(self):
        assert self.path=="/api/tags"
        self.respond({"models":[{"name":"test:local"},{"name":"skip-cloud"}]})
    def do_POST(self):
        assert self.path=="/api/chat"
        calls.append(json.loads(self.rfile.read(int(self.headers['content-length']))))
        self.respond({"message":{"content":"<think>private</think>Hola, señor."}})

def start(port,handler):
    service=ThreadingHTTPServer(("127.0.0.1",port),handler)
    threading.Thread(target=service.serve_forever,daemon=True).start()
    return service

if __name__=="__main__":
    real=os.getenv('REAL_OLLAMA')
    if not real:
        fixture=start(11434,Fixture)
        assert server.models()==["test:local"]
        assert server.ask(dict(model="test:local",prompt="hola"))["answer"]=="Hola, señor."
        calls.clear()
    start(8765,server.Handler)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which("google-chrome"))
        p=browser.new_page(viewport={"width":1366,"height":768})
        errors=[]
        p.on("pageerror",lambda e: errors.append(str(e)))
        p.on("dialog",lambda d:d.accept())
        url="http://"+server.HOST
        if not real:
            p.add_init_script("""
                window.SpeechRecognition=class {
                    start(){window.testMic=this}
                    abort(){this.onend()}
                    stop(){this.onresult({results:[[{transcript:'prueba de voz'}]]});this.onend()}
                };
                Object.defineProperty(window,'speechSynthesis',{value:{
                    getVoices:()=>[],cancel:()=>{},speak:u=>{window.testVoice=u}
                }});
            """)
        p.goto(url)
        assert p.request.post(url+"/chat",data={"prompt":"x"}).status==403
        p.locator("#model option").first.wait_for(state="attached")
        def click(name):
            p.get_by_role('button',name=name,exact=True).click(timeout=4000)
        if not real:
            click('Activar micrófono')
            assert p.inner_text('#phase')=='ESCUCHANDO'
            click('Detener dictado')
            assert p.input_value('#prompt')=='prueba de voz'
            click('Ajustes')
            click('Probar voz')
            assert p.inner_text('#phase')=='RESPONDIENDO'
            click('Silenciar')
            assert p.inner_text('#phase')=='EN ESPERA'
            print('Simulated browser speech controls passed',flush=True)
            for page in ['Memoria','Notas','Tareas']:
                click(page)
                p.fill('#value','Ejemplo '+page)
                click('Añadir')
                click('Editar')
                p.fill('#value','Revisión '+page)
                click('Guardar')
                if page=='Tareas':
                    click('Completar')
                    click('Reabrir')
            click('Recordatorios')
            p.fill('#value','Aviso')
            p.fill('#due','2035-04-04T13:00')
            click('Añadir')
            p.evaluate("Date.now=()=>Date.parse('2035-04-04T13:01')")
            click('Entendido')
            click('Ajustes')
            p.check('#share')
            p.check('#light')
            click('Chat')
        p.fill('#prompt','Responde con una palabra. ¿De qué color es el cielo despejado?')
        click('Enviar ↑')
        p.locator("#prompt:enabled").wait_for(timeout=140000)
        assert not p.input_value('#prompt'),p.inner_text('#notice')
        answer=p.locator('#thread article:last-child').inner_text()
        assert len(answer)>7
        print("Browser answer",answer[:180],flush=True)
        p.reload()
        assert p.locator('#thread article:last-child').inner_text()==answer
        if not real:
            assert 'Revisión Memoria' in str(calls) and 'Revisión Notas' not in str(calls)
            assert calls[0]['keep_alive']==0
            click('Ajustes')
            p.uncheck('#share')
            click('Chat')
            p.fill('#prompt','Segunda')
            click('Enviar ↑')
            p.locator("#prompt:enabled").wait_for(timeout=140000)
            assert len(calls[-1]['messages'])==4 and 'Revisión Memoria' not in str(calls[-1])
            click('＋ Nueva conversación')
            p.locator('#history button').first.click()
            click('Eliminar chat')
            for name in ['Recordatorios','Tareas','Memoria','Notas']:
                click(name)
                click('Eliminar')
            fixture.shutdown()
            fixture.server_close()
            click('Ajustes')
            click('Actualizar modelos')
            p.wait_for_selector('#notice:not([hidden])')
            print("CRUD, alerts, memory privacy, history, offline fallback passed",flush=True)
        assert not errors,errors
        browser.close()
