import calls
from unittest.mock import Mock,patch
import os,subprocess
import server
import shutil
from check import start,Fixture
from playwright.sync_api import sync_playwright,expect

assert calls.packet("02:11:22:33:44:55")==b'\xff'*6+bytes.fromhex("021122334455")*16
with patch.object(server.sys,'platform','win32'), patch.dict(os.environ,{'SystemRoot':'C:/Windows'}), patch.object(subprocess,'run') as invoke:
    server.launch_phone_link()
    script=invoke.call_args.args[0][-1]
subprocess.run(['pwsh','-NoProfile','-Command','[void][scriptblock]::Create($env:LAUNCH_SCRIPT)'],
               env={**os.environ,'LAUNCH_SCRIPT':script},check=True)
server.launch_phone_link=Mock()
start(11434,Fixture)
start(8765,server.Handler)
calls.start(server.Handler,server.ROOT)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which("google-chrome"),
        args=['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--autoplay-policy=no-user-gesture-required'])
    a,b=browser.new_page(),browser.new_page()
    errors=[]
    for page in [a,b]:
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.set_default_timeout(12000)
        page.on('dialog',lambda d:d.accept())
    a.add_init_script("""
    window.SpeechRecognition=class {
      start(){window.testMic=this}
      abort(){}
    };
    Object.defineProperty(window,'speechSynthesis',{value:{
      getVoices:()=>[],cancel:()=>{},speak:u=>{window.testVoice=u}
    }});
    """)
    def click(page,label):
        page.get_by_role('button',name=label,exact=True).click()
    a.goto('http://127.0.0.1:8765')
    a.locator('#model option').first.wait_for(state='attached')
    click(a,'Llamadas')
    expect(a.locator('#allowJarvis')).not_to_be_checked()
    a.locator('#allowJarvis').check()
    click(a,'Probar llamada')
    expect(a.locator('#incomingTitle')).to_have_text('JARVIS')
    assert a.evaluate("typeof window.testMic")== 'undefined'
    click(a,'Desactivar llamadas de JARVIS')
    expect(a.locator('#incoming')).not_to_be_visible()
    expect(a.locator('#allowJarvis')).not_to_be_checked()
    a.locator('#allowJarvis').check()
    click(a,'Recordatorios')
    a.fill('#value','Prueba privada')
    a.fill('#due','2035-04-04T13:00')
    click(a,'Añadir')
    a.evaluate("Date.now=()=>Date.parse('2035-04-04T13:01')")
    expect(a.locator('#incoming')).to_be_visible()
    expect(a.locator('#reason')).not_to_contain_text('privada')
    click(a,'Aceptar')
    expect(a.locator('#reason')).to_contain_text('Prueba privada')
    click(a,'Colgar')
    click(a,'Llamadas')
    print('Opt-in, revoke, privacy, scheduled call and accept passed',flush=True)
    click(a,'Llamar a JARVIS')
    expect(a.locator('#phase')).to_have_text('ESCUCHANDO')
    a.evaluate("()=>{testMic.onresult({results:[[{transcript:'hola'}]]});testMic.onend()}")
    expect(a.locator('#callStatus')).to_have_text('Hola, señor.')
    assert a.evaluate("testVoice.text")=="Hola, señor."
    click(a,'Colgar')
    a.locator('#phone > summary').click()
    a.fill('#number','*123#')
    click(a,'Revisar llamada')
    expect(a.locator('#confirmPhone')).not_to_be_visible()
    a.get_by_text('Contactos de JARVIS',exact=True).click()
    a.fill('#alias','Mamá')
    a.fill('#mobile','+1 202 555 0143')
    click(a,'Guardar contacto')
    a.reload()
    a.locator('#model option').first.wait_for(state='attached')
    click(a,'Chat')
    click(a,'☎ Mamá')
    expect(a.locator('#who')).to_have_text('Mamá · +12025550143')
    click(a,'Cancelar')
    click(a,'Activar micrófono')
    a.evaluate("()=>{testMic.onresult({results:[[{transcript:'Jarvis, llama a mamá'}]]});testMic.onend()}")
    expect(a.locator('#dialer')).to_have_attribute('href','tel:+12025550143')
    click(a,'Cancelar')
    click(a,'Chat')
    a.fill('#prompt','Jarvis, llama a mama.')
    click(a,'Enviar ↑')
    expect(a.locator('#dialer')).to_have_attribute('href','tel:+12025550143')
    click(a,'Cancelar')
    server.launch_phone_link.assert_not_called()
    click(a,'Llamar a JARVIS')
    a.evaluate("()=>{testMic.onresult({results:[[{transcript:'llama a mamá'}]]});testMic.onend()}")
    expect(a.locator('#who')).to_have_text('Mamá · +12025550143')
    a.context.grant_permissions(['clipboard-read','clipboard-write'])
    click(a,'Copiar y abrir Enlace Móvil')
    expect(a.locator('#result')).to_contain_text('Ctrl+V')
    assert a.evaluate("navigator.clipboard.readText()")=='+12025550143'
    server.launch_phone_link.assert_called_once_with()
    click(a,'Cancelar')
    print('Phone Link script parsed, simulated handoff, clipboard, voice and cancellation passed',flush=True)
    click(a,'Emparejar dispositivo')
    a.locator('#ticket svg').wait_for()
    url=a.input_value('#ticket input')
    b.goto(url)
    assert b.request.post(calls.LOCAL+'/phone-link',data={'open':True}).status==403
    assert b.request.get(calls.LOCAL+'/models').status==404
    click(b,'Vincular')
    expect(a.locator('#callStatus')).to_have_text('Vinculado')
    assert b.request.post(calls.LOCAL+'/signal',headers={'Origin':calls.LOCAL},
        data={'op':'join','invite':url.split('#')[1]}).status==400
    print('AI call, QR, isolated guest and invite replay passed',flush=True)
    expect(a.locator('#allowJarvis')).to_be_checked()
    a.locator('#relayReminder').check()
    b.set_viewport_size({'width':360,'height':740})
    b.locator('#allowJarvis').check()
    click(a,'Probar llamada')
    expect(b.locator('#incoming')).to_be_visible()
    expect(b.locator('#reason')).to_have_text('Aviso del PC vinculado')
    click(b,'Rechazar')
    click(a,'Rechazar')
    click(a,'Llamar')
    expect(b.locator('#incomingTitle')).to_have_text('JARVIS')
    expect(b.locator('#subtitle')).to_have_text('Te está llamando')
    assert b.locator('#incoming').evaluate('(d)=>d.scrollWidth<=d.clientWidth')
    print('Private linked alert and phone viewport caller identity passed',flush=True)
    click(b,'Rechazar')
    expect(a.locator('#callStatus')).to_have_text('Llamada rechazada')
    click(b,'Llamar')
    click(a,'Aceptar')
    for page in [a,b]:
        expect(page.locator('#callStatus')).to_have_text('Llamada activa',timeout=20000)
        expect(page.locator('#remote')).to_have_js_property('paused',False)
        assert page.evaluate("document.querySelector('audio').srcObject.getAudioTracks()[0].readyState")=='live'
    click(b,'Silenciar')
    click(b,'Reactivar')
    click(b,'Colgar')
    for page in [a,b]:
        expect(page.locator('#callStatus')).to_have_text('Llamada finalizada')
        assert page.evaluate("document.querySelector('audio').srcObject===null")
    click(a,'Desvincular')
    assert not errors,errors
    print('WebRTC audio live in both browsers, reject, mute, unmute and hangup passed',flush=True)
    browser.close()
