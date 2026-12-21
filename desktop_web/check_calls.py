import calls
import server
import shutil
from check import start,Fixture
from playwright.sync_api import sync_playwright,expect

assert calls.packet("02:11:22:33:44:55")==b'\xff'*6+bytes.fromhex("021122334455")*16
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
    click(a,'Llamar a JARVIS')
    expect(a.locator('#phase')).to_have_text('ESCUCHANDO')
    a.evaluate("()=>{testMic.onresult({results:[[{transcript:'hola'}]]});testMic.onend()}")
    expect(a.locator('#callStatus')).to_have_text('Hola, señor.')
    assert a.evaluate("testVoice.text")=="Hola, señor."
    click(a,'Colgar')
    click(a,'Emparejar dispositivo')
    a.locator('#ticket svg').wait_for()
    url=a.input_value('#ticket input')
    b.goto(url)
    assert b.request.get(calls.LOCAL+'/models').status==404
    click(b,'Vincular')
    expect(a.locator('#callStatus')).to_have_text('Vinculado')
    assert b.request.post(calls.LOCAL+'/signal',headers={'Origin':calls.LOCAL},
        data={'op':'join','invite':url.split('#')[1]}).status==400
    print('AI call, QR, isolated guest and invite replay passed',flush=True)
    click(a,'Llamar')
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
