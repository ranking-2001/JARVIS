'use strict';
window.createIncoming=function({host,panel,unlock,tone,available,relay,converse}){
 const storage='jarvis.incoming.1';
 const allowed=()=>localStorage.getItem(storage)==='yes';
 const node=(parent,sel)=>parent.querySelector(sel);
 const settings=document.createElement('div');
 settings.className='callPrefs';
 settings.innerHTML=`
 <label class="allow"><span>Permitir llamadas de JARVIS<small>A cualquier hora · solo dentro de la web</small></span><input type="checkbox" id="allowJarvis" role="switch"></label>
 <div class="rules" hidden>
 ${host?`<p>Recibe una llamada cuando venza un recordatorio. El contenido se lee al aceptar.</p>
 <label><input id="briefEnabled" type="checkbox"> Resumen diario</label>
 <input id="briefAt" aria-label="Hora del resumen" type="time" value="18:00">
 <label><input id="relayReminder" type="checkbox"> Avisar también al dispositivo vinculado durante esta sesión</label>`:
 '<p>Recibirás un aviso sin detalles privados cuando el PC vinculado lo solicite.</p>'}
 <button id="previewRing">Probar llamada</button>
 </div>
 <small id="callFeedback" role="status"></small>`;
 panel.prepend(settings);
 const find=s=>node(settings,s);
 const toggle=find('#allowJarvis'),feedback=find('#callFeedback');
 const dialog=document.createElement('dialog');
 dialog.id='incoming';
 dialog.setAttribute('aria-labelledby','incomingTitle');
 dialog.innerHTML=`
 <div class="channel"><i></i><span>LLAMADA ENTRANTE</span></div>
 <div class="signalOrb" aria-hidden="true"><i></i><i></i><i></i><b>J</b></div>
 <h2 id="incomingTitle">JARVIS</h2>
 <div id="subtitle"></div>
 <p id="reason"></p>
 <div id="actions"></div>
 <button id="revoke">Desactivar llamadas de JARVIS</button>`;
 document.body.append(dialog);
 const part=s=>node(dialog,s);
 const actions=part('#actions'),reason=part('#reason');
 const oldTitle=document.title;
 let session=null,repeat,limit,note,spoken;
 const phoneIcon='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M5 2h3l2 5-2.5 2.5a15 15 0 0 0 7 7L17 14l5 2v3c0 2-1 3-3 3C10 21 3 14 2 5q0-3 3-3"/></svg>';
 function action(label,style,fn){
  const b=document.createElement('button');b.className=style;b.type='button';
  b.innerHTML=phoneIcon;b.append(label);
  b.onclick=()=>{unlock();fn()};actions.append(b);
 }
 function hush(){
  clearInterval(repeat);clearTimeout(limit);note?.close();note=null;
  document.title=oldTitle;
 }
 function close(){
  if(!session)return;
  hush();session=null;
  if(spoken){spoken=null;window.speechSynthesis?.cancel()}
  dialog.close();actions.replaceChildren();
 }
 function reject(){
  const fn=session?.reject;close();fn?.();
 }
 dialog.oncancel=e=>{e.preventDefault();reject()};
 function refresh(){
  toggle.checked=allowed();find('.rules').hidden=!toggle.checked;
  if(!toggle.checked){
   if(host)find('#relayReminder').checked=false;
   if(session?.auto)close();
  }
  feedback.textContent=toggle.checked?'Permiso activo mientras esta página siga abierta.':'Llamadas automáticas desactivadas.';
 }
 function permission(on){
  if(on)unlock();
  localStorage.setItem(storage,on?'yes':'no');refresh();
 }
 toggle.onchange=()=>permission(toggle.checked);
 part('#revoke').onclick=()=>permission(false);
 window.addEventListener('storage',e=>{if(e.key===storage||!e.key)refresh()});
 function present(s){
  if(session||dialog.open)return false;
  session=s;dialog.dataset.state='ring';
  const name=s.name||'JARVIS';
  part('h2').textContent=name;
  part('#subtitle').textContent='Te está llamando';
  part('.channel span').textContent='LLAMADA ENTRANTE';
  part('.signalOrb b').textContent=name[0];
  reason.textContent=s.reason;
  part('#revoke').hidden=!s.auto;
  action('Rechazar','decline',reject);
  action('Aceptar','answer',()=>{
   if(s.auto&&!allowed()){close();return}
   hush();
   if(!s.auto){close();s.accept();return}
   dialog.dataset.state='talk';
   part('.channel span').textContent='EN LÍNEA';
   part('#subtitle').textContent='Mensaje de voz';
   reason.textContent=s.text;actions.replaceChildren();
   action('Colgar','decline',close);
   if(host)action('Hablar con JARVIS','answer',()=>{close();converse()});
   if(window.speechSynthesis){
    const u=new SpeechSynthesisUtterance(s.text.slice(0,2000));
    u.lang='es-ES';
    const local=window.speechSynthesis.getVoices().filter(v=>v.localService&&v.lang.startsWith('es'));
    u.voice=local.find(v=>host&&v.voiceURI===prefs.voice)||local[0]||null;
    if(u.voice){spoken=u;u.onend=u.onerror=()=>{if(spoken===u)spoken=null};window.speechSynthesis.speak(u)}
    else part('#subtitle').textContent='Mensaje · sin voz española local';
   }
  });
  dialog.showModal();
  document.title=name+' te está llamando';
  tone();repeat=setInterval(tone,1950);
  limit=setTimeout(reject,45000);
  if(document.hidden&&window.Notification?.permission==='granted'){
   try{note=new Notification(document.title,{body:s.reason,tag:'jarvis-incoming'});note.onclick=()=>window.focus()}catch{}
  }
  return true;
 }
 function auto(kind,text,forward=true){
  if(!allowed()||!available()||session||document.querySelector('dialog[open]'))return false;
  const shown=present({auto:true,reason:kind,text});
  if(shown&&host&&forward&&find('#relayReminder').checked)relay();
  return shown;
 }
 find('#previewRing').onclick=()=>{
  if(!auto('Prueba de llamada','A su servicio, señor. El aviso de llamada funciona correctamente.'))
   feedback.textContent='Termina primero la sesión activa.';
 };
 if(host){
  const daily=find('#briefEnabled'),at=find('#briefAt');
  daily.checked=!!prefs.briefEnabled;at.value=prefs.briefAt||'18:00';at.disabled=!daily.checked;
  daily.onchange=()=>{at.disabled=!daily.checked;prefs.briefEnabled=daily.checked;persist()};
  at.onchange=()=>{at.value=at.value||'18:00';prefs.briefAt=at.value;persist()};
  window.reminderCall=due=>auto('Agenda · '+due.length+(due.length===1?' recordatorio':' recordatorios'),
    'Señor, le recuerdo lo siguiente. '+due.map(r=>r.text).join('. '));
  setInterval(()=>{
   if(!allowed()||!daily.checked)return;
   const now=new Date(),date=now.toDateString();
   if(now.toTimeString().slice(0,5)!==at.value||localStorage.getItem(storage+'.last')===date)return;
   const tasks=db.entries.filter(r=>r.type==='Tareas'&&!r.done);
   const next=db.entries.filter(r=>r.at>Date.now()&&!r.sent).sort((a,b)=>a.at-b.at)[0];
   const message=(tasks.length?'Tareas pendientes, '+tasks.length+'. '+tasks.slice(0,3).map(t=>t.text).join('. '):'No hay tareas pendientes.')+
     (next?' Próximo recordatorio, '+fmt(next.at)+'. '+next.text:' No hay más recordatorios.');
   if(auto('Resumen diario',message))localStorage.setItem(storage+'.last',date);
  },5000);
 }
 refresh();
 window.addEventListener('pagehide',close);
 return {present,close,remote:()=>auto('Aviso del PC vinculado','Señor, tiene un aviso de JARVIS. Revise la pantalla del ordenador.',false),
  clearRelay:()=>{if(host)find('#relayReminder').checked=false},active:()=>!!session};
};
