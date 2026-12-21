(()=>{
'use strict';
const panel=document.getElementById('callPanel'),host=!!document.getElementById('chat');
panel.innerHTML=`
<div id="callStatus" role="status">Sin conexión</div>
<audio id="remote" autoplay playsinline></audio>
<div id="line"></div>
<div id="ticket"></div>
<label>Tono de llamada<select id="ring"><option value="440">Órbita</option><option value="660">Cristal</option><option value="330">Grave</option></select></label>
<small>Mantén ambas páginas abiertas. La sesión dura hasta dos horas. El audio viaja directamente por WebRTC.</small>`;
const status=panel.querySelector('#callStatus'),line=panel.querySelector('#line'),ticket=panel.querySelector('#ticket'),audio=panel.querySelector('audio'),ring=panel.querySelector('#ring');
let key='',ready=false,pc=null,stream=null,offer=null,timer,ringTimer,ctx,stamp=0,mode='idle',mic=null,voice=null,muted=false;
const invite=location.hash.slice(1);
if(!host)history.replaceState(null,'','/');
ring.value=localStorage.getItem('jarvis.ringtone')||'440';
ring.onchange=()=>{localStorage.setItem('jarvis.ringtone',ring.value);unlock();tone()};
function unlock(){
 if(!window.AudioContext)return;
 ctx??=new AudioContext();ctx.resume().catch(()=>{});
}
function tone(){
 if(!ctx)return;
 const osc=ctx.createOscillator(),gain=ctx.createGain();
 osc.frequency.value=Number(ring.value);gain.gain.value=.08;
 gain.gain.exponentialRampToValueAtTime(.001,ctx.currentTime+.65);
 osc.connect(gain).connect(ctx.destination);osc.start();osc.stop(ctx.currentTime+.7);
}
async function signal(op,extra={}){
 const res=await fetch('/signal',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({op,key,...extra}),signal:AbortSignal.timeout(8000)});
 const data=await res.json();if(!res.ok)throw Error(data.error||'No se pudo conectar.');return data;
}
function btn(label,fn,style=''){
 const b=document.createElement('button');b.textContent=label;b.className=style;
 b.onclick=async()=>{unlock();b.disabled=true;try{await fn(b)}catch(e){status.textContent=e.message}finally{b.disabled=false}};
 line.append(b);return b;
}
const incomingUI=window.createIncoming({host,panel,unlock,tone,
 available:()=>mode==='idle'&&(!host||(!busy&&!recognition&&!speech)),
 relay:()=>{if(ready&&key)signal('ping').catch(()=>{status.textContent='No se pudo enviar el aviso al dispositivo.'})},
 converse:()=>{show('Llamadas');try{assistant()}catch(e){status.textContent=e.message}}
});
function reset(message='Llamada finalizada'){
 incomingUI.close();if(!key)incomingUI.clearRelay();
 stamp++;clearTimeout(timer);clearInterval(ringTimer);
 if(mic){mic.onend=null;mic.abort();mic=null}
 if(voice){voice=null;speechSynthesis.cancel()}
 pc?.close();pc=null;stream?.getTracks().forEach(t=>t.stop());stream=null;audio.srcObject=null;
 offer=null;mode='idle';muted=false;window.inCall=false;
 if(host)phase();
 idle(message);
}
function idle(message){
 status.textContent=message;line.replaceChildren();
 if(!key){
  if(host){
   btn('Llamar a JARVIS',assistant,'accept');
   btn('Emparejar dispositivo',pair);
   btn('Despertar otro PC',async()=>{
    if(confirm('¿Enviar la señal a la MAC configurada en este equipo?')){
     await signal('wake');status.textContent='Señal enviada. Comprueba el otro equipo.';
    }
   });
  }else btn('Vincular',pair,'accept');
 }else{
  if(ready)btn('Llamar',()=>connect(null),'accept');
  btn('Desvincular',()=>{signal('leave').catch(()=>{});key='';ready=false;ticket.replaceChildren();reset('Sesión cerrada')});
 }
}
async function pair(){
 const r=await signal(host?'create':'join',{invite});
 key=r.key;ready=!host;
 if(host){
  const info=document.createElement('p');
  info.textContent=r.url.startsWith('http:')?'Prueba local en otra ventana de este PC. Para otro equipo configura HTTPS privado.':'Escanea en el otro dispositivo. Enlace privado de un uso, válido tres minutos.';
  ticket.replaceChildren(info);
  if(r.qr){
   const svg=new DOMParser().parseFromString(r.qr,'image/svg+xml').documentElement;
   if(svg.localName==='svg')ticket.append(document.importNode(svg,true));
  }
  const link=document.createElement('input');link.readOnly=true;link.value=r.url;link.onclick=()=>link.select();ticket.append(link);
 }
 idle(ready?'Vinculado':'Esperando dispositivo…');poll(key);
}
async function poll(session){
 if(session!==key)return;
 try{
  const result=await signal('poll');
  if(session!==key)return;
  for(const event of result.events){
   if(event.type==='ready'){ready=true;ticket.replaceChildren();idle('Vinculado')}
   if(event.type==='ping'&&!host)incomingUI.remote();
   if(event.type==='offer'){
    if(incomingUI.active()){signal('reject').catch(()=>{});continue}
    if(mode!=='idle'){signal('hangup').catch(()=>{});reset('Llamadas simultáneas. Reintenta.');continue}
    if(host){show('Llamadas');quiet()}
    offer=event;mode='ring';status.textContent='Llamada entrante';line.replaceChildren();
    incomingUI.present({name:host?'Dispositivo vinculado':'JARVIS',reason:host?'Llamada de audio · WebRTC':'Audio en directo desde el PC vinculado',
     accept:()=>connect(event),reject:()=>end('reject')});
   }
   if(event.type==='answer'&&pc)await pc.setRemoteDescription(event);
   if(['reject','hangup'].includes(event.type))reset(event.type==='reject'?'Llamada rechazada':'Llamada finalizada');
  }
  setTimeout(()=>poll(session),mode==='idle'?1100:410);
 }catch(e){if(session===key){key='';ready=false;ticket.replaceChildren();reset(e.message)}}
}
function end(op='hangup'){
 if(key)signal(op).catch(()=>{});
 reset();
}
function controls(){
 line.replaceChildren();
 btn('Silenciar',b=>{
  muted=!muted;b.textContent=muted?'Reactivar':'Silenciar';
  stream?.getAudioTracks().forEach(t=>t.enabled=!muted);
  if(mode==='ai'){
   if(muted){mic?.abort();status.textContent='Micrófono silenciado'}
   else if(!mic&&!voice&&!busy)listen(stamp);
  }
 });
 btn('Colgar',()=>end(),'hang');
}
async function connect(incoming){
 clearInterval(ringTimer);clearTimeout(timer);
 const id=++stamp;mode='rtc';window.inCall=true;
 if(host){recognition?.abort();quiet()}
 controls();status.textContent='Conectando audio…';
 timer=setTimeout(()=>end(),50000);
 try{
  const media=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true},video:false});
  if(id!==stamp){media.getTracks().forEach(t=>t.stop());return}
  stream=media;
  const peer=pc=new RTCPeerConnection({iceServers:[]});
  for(const track of stream.getAudioTracks()){track.enabled=!muted;peer.addTrack(track,media)}
  peer.ontrack=e=>{
   if(id!==stamp)return;
   audio.srcObject=e.streams[0];
   audio.play().catch(()=>{if(id===stamp)btn('Oír audio',()=>audio.play())});
  };
  peer.onconnectionstatechange=()=>{
   if(id!==stamp)return;
   if(peer.connectionState==='connected'){clearTimeout(timer);status.textContent='Llamada activa'}
   if(peer.connectionState==='failed'){end();status.textContent='No hay ruta directa de audio.'}
  };
  if(incoming)await peer.setRemoteDescription(incoming);
  await peer.setLocalDescription(incoming?await peer.createAnswer():await peer.createOffer());
  if(peer.iceGatheringState!=='complete')await new Promise(resolve=>{
   peer.onicegatheringstatechange=()=>{if(peer.iceGatheringState==='complete')resolve()};setTimeout(resolve,4500);
  });
  if(id!==stamp)return;
  status.textContent=incoming?'Conectando…':'Llamando…';
  await signal(incoming?'answer':'offer',{sdp:peer.localDescription.sdp});
 }catch(e){if(id===stamp){end();status.textContent='No se pudo conectar. Comprueba el micrófono y el enlace. '+e.message}}
}
function assistant(){
 if(busy||!ui.model.value)throw Error('Espera al modelo local o selecciónalo en Ajustes.');
 if(!(window.SpeechRecognition||window.webkitSpeechRecognition)||!synth)throw Error('Este navegador no ofrece voz y dictado.');
 if(!confirm('El navegador podría enviar audio a su proveedor. JARVIS alternará escucha y respuesta hasta que cuelgues. La conversación se guardará en el historial. ¿Continuar?'))return;
 recognition?.abort();quiet();mode='ai';window.inCall=true;controls();listen(++stamp);
}
function listen(id){
 if(id!==stamp||muted)return;
 const Speech=window.SpeechRecognition||window.webkitSpeechRecognition;
 const m=mic=new Speech();m.lang='es-ES';let phrase='';
 status.textContent='Te escucho…';phase('listen');
 m.onresult=e=>{phrase=e.results[0][0].transcript.trim()};
 m.onerror=e=>{if(id===stamp&&!muted)reset('Dictado interrumpido · '+e.error)};
 m.onend=async()=>{
  if(id!==stamp)return;
  mic=null;if(muted)return;
  if(!phrase||/^(cuelga|colgar|terminar llamada)[.!]?$/i.test(phrase)){reset();return}
  if(window.phoneCommand(phrase,()=>reset('Llamada con la IA finalizada')))return;
  const s=current(),model=ui.model.value;
  const memory=prefs.share?db.entries.filter(x=>x.type==='Memoria').map(x=>x.text).join('\n').slice(0,6000):'';
  try{
   busy=true;ui.new.disabled=true;ui.send.querySelector('button').disabled=true;
   status.textContent='Procesando · '+phrase;phase('think');
   const {answer}=await request('/chat',{prompt:phrase,model,memory,light:prefs.light,history:s?.turns.slice(-8)||[]});
   if(id!==stamp)return;
   const session=s||{id:crypto.randomUUID(),turns:[]};
   session.turns.push({role:'user',content:phrase},{role:'assistant',content:answer});session.time=Date.now();
   db.sessions=[session,...db.sessions.filter(x=>x!==session)];db.selected=session.id;persist();
   status.textContent=answer;phase('reply');
   const u=voice=new SpeechSynthesisUtterance(answer.slice(0,3500));u.lang='es-ES';
   u.voice=synth.getVoices().find(v=>v.voiceURI===prefs.voice)||synth.getVoices().find(v=>v.localService&&v.lang.startsWith('es'))||null;
   u.onend=()=>{if(id===stamp){voice=null;listen(id)}};
   u.onerror=()=>{if(id===stamp)reset('No se pudo leer la respuesta. Consulta el historial.')};
   synth.speak(u);
  }catch(e){if(id===stamp)reset(e.message)}
  finally{busy=false;if(page==='Chat')chat();else{ui.new.disabled=false;historyList()}}
 };
 try{m.start()}catch(e){reset(e.message)}
}
window.addEventListener('pagehide',()=>{
 if(key)fetch('/signal',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({op:'leave',key}),keepalive:true}).catch(()=>{});
 key='';reset();
});
idle(host?'Línea disponible':'Invitación privada');
})();
