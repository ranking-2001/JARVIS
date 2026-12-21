'use strict';
const $=id=>document.getElementById(id);
const ui=Object.fromEntries([...document.querySelectorAll('[id]')].map(e=>[e.id,e]));
const key='jarvis.desktop.v1';
const db={sessions:[],entries:[],settings:{},...JSON.parse(localStorage.getItem(key)||'{}')};
const prefs=db.settings;
const pages=['Chat','Tareas','Recordatorios','Notas','Memoria','Llamadas','Ajustes'];
let page='',editing=null,busy=false,recognition=null,speech=null;
const current=()=>db.sessions.find(s=>s.id===db.selected);
const fmt=t=>new Date(t).toLocaleString('es-ES',{dateStyle:'medium',timeStyle:'short'});
function el(tag,text,parent){
 const e=document.createElement(tag);e.textContent=text;parent.append(e);return e;
}
function button(parent,label,click){
 const e=el('button',label,parent);e.type='button';e.onclick=click;return e;
}
function notice(text=''){ui.notice.textContent=text;ui.notice.hidden=!text}
function persist(){
 try{localStorage.setItem(key,JSON.stringify(db))}
 catch{notice('No se pudo guardar. Comprueba el espacio y los permisos del navegador.')}
}
function phase(mode='idle'){
 ui.core.dataset.mode=mode;
 ui.phase.textContent={idle:'EN ESPERA',listen:'ESCUCHANDO',think:'PROCESANDO',reply:'RESPONDIENDO'}[mode];
 ui.talk.textContent=recognition?'Detener dictado':speech?'Silenciar':'Activar micrófono';
}
function historyList(){
 ui.history.replaceChildren();
 const q=ui.search.value.toLowerCase();
 for(const s of db.sessions){
  if(!s.turns.some(t=>t.content.toLowerCase().includes(q)))continue;
  const b=button(ui.history,s.turns[0].content,()=>openChat(s.id));
  b.title=fmt(s.time);b.classList.toggle('active',s===current());b.disabled=busy;
 }
}
function openChat(id){
 if(busy)return;
 db.selected=id;ui.prompt.value='';persist();show('Chat');
}
function bubble(role,content){
 const row=el('article','',ui.thread);row.className=role;
 el('b',role==='user'?'TÚ':'JARVIS',row);row.append(content);
 ui.thread.scrollTop=ui.thread.scrollHeight;
}
function chat(){
 ui.thread.replaceChildren();ui.title.textContent='Conversación';
 const s=current();
 if(!s)bubble('assistant','A su servicio, señor. ¿En qué puedo ayudarle?');
 else{
  for(const t of s.turns)bubble(t.role,t.content);
  if(!busy)button(ui.title,'Eliminar chat',()=>{
   if(confirm('¿Eliminar esta conversación del historial?')){
    db.sessions=db.sessions.filter(x=>x!==s);openChat(null);
   }
  });
 }
 if(busy){bubble('user',ui.prompt.value);bubble('assistant','Procesando en el PC…')}
 ui.prompt.disabled=busy;ui.send.querySelector('button').disabled=busy;ui.new.disabled=busy;
 historyList();
}
function show(next){
 if(recognition)recognition.abort();
 page=next;notice();ui.title.textContent=page;
 document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('active',b.textContent===page));
 ui.chat.hidden=page!=='Chat';ui.settings.hidden=page!=='Ajustes';
 ui.callPanel.hidden=page!=='Llamadas';
 ui.records.hidden=!ui.chat.hidden||!ui.settings.hidden||!ui.callPanel.hidden;
 if(page==='Chat')chat();
 else if(!ui.records.hidden){resetForm();records()}
}
function resetForm(){
 editing=null;ui.edit.reset();ui.due.hidden=page!=='Recordatorios';ui.due.required=!ui.due.hidden;
 ui.save.textContent='Añadir';ui.cancel.hidden=true;
}
function records(){
 ui.items.replaceChildren();
 const list=db.entries.filter(r=>r.type===page);
 if(page==='Recordatorios')list.sort((a,b)=>a.at-b.at);
 if(page==='Memoria')el('p',prefs.share?'Se comparte con el modelo local hasta un máximo de 6000 caracteres.':'Privada. Puedes incluirla en las consultas desde Ajustes.',ui.items);
 if(!list.length)el('p','Sin registros. Añade el primero arriba.',ui.items);
 for(const r of list){
  const card=el('article',r.text,ui.items);
  if(r.at)el('small',fmt(r.at)+(r.sent?' · Avisado':''),card);
  const actions=el('div','',card);
  if(page==='Tareas'){
   card.classList.toggle('done',!!r.done);
   button(actions,r.done?'Reabrir':'Completar',()=>{r.done=!r.done;persist();records()});
  }
  button(actions,'Editar',()=>{
   editing=r;ui.value.value=r.text;ui.due.value=r.date||'';ui.save.textContent='Guardar';ui.cancel.hidden=false;ui.value.focus();
  });
  button(actions,'Eliminar',()=>{
   if(!confirm('¿Eliminar este registro?'))return;
   db.entries=db.entries.filter(x=>x!==r);if(editing===r)resetForm();persist();records();
  });
 }
}
ui.cancel.onclick=resetForm;
ui.edit.onsubmit=e=>{
 e.preventDefault();notice();
 const text=ui.value.value.trim();if(!text)return notice('Escribe el contenido.');
 const date=ui.due.hidden?'':ui.due.value,at=date?Date.parse(date):0;
 if(date&&!(at>Date.now()))return notice('Elige una fecha futura.');
 const r=editing||{type:page};
 if(!editing)db.entries.unshift(r);
 Object.assign(r,{text,date,at,sent:false});persist();resetForm();records();
};
function checkTime(){
 ui.clock.textContent=new Date().toLocaleTimeString('es-ES');
 const due=db.entries.filter(x=>x.at&&!x.sent&&x.at<=Date.now());
 if(!due.length){
  if(ui.pending.childElementCount&&!ui.alerts.open&&!window.inCall&&!document.querySelector('dialog[open]'))ui.alerts.showModal();
  return;
 }
 const ringing=window.reminderCall?.(due);
 for(const r of due){
  r.sent=true;if(ringing)continue;el('p',r.text,ui.pending);
  if(window.Notification?.permission==='granted')try{new Notification('JARVIS · Recordatorio',{body:r.text})}catch{}
 }
 persist();if(!ringing&&!document.querySelector('dialog[open]')&&!window.inCall)ui.alerts.showModal();
 if(page==='Recordatorios')records();
}
ui.alerts.onclose=()=>ui.pending.replaceChildren();ui.ack.onclick=()=>ui.alerts.close();
ui.notify.onclick=async()=>{
 try{notice((await Notification.requestPermission())==='granted'?'Notificaciones permitidas.':'Seguirás viendo avisos dentro de la página.')}
 catch{notice('Este navegador solo admite avisos dentro de la página.')}
};
async function request(path,data){
 const r=await fetch(path,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{});
 const result=await r.json();if(!r.ok)throw Error(result.error||'Petición rechazada.');return result;
}
async function refresh(){
 ui.refresh.disabled=true;ui.model.replaceChildren();
 try{
  const {models}=await request('/models');
  for(const name of models)ui.model.add(new Option(name,name));
  if(!models.length)throw Error('No hay modelos locales instalados en Ollama.');
  ui.model.value=models.includes(prefs.model)?prefs.model:models.find(n=>n.startsWith('qwen'))||models[0];
  ui.model.onchange();notice();
 }catch(e){ui.modelState.textContent='Ollama sin modelo disponible';ui.model.add(new Option('Sin modelo',''));notice(e.message)}
 finally{ui.refresh.disabled=false}
}
ui.model.onchange=()=>{prefs.model=ui.model.value;ui.modelState.textContent=prefs.model;persist()};
ui.refresh.onclick=refresh;
for(const k of ['share','light','speak']){
 ui[k].checked=!!prefs[k];ui[k].onchange=()=>{prefs[k]=ui[k].checked;persist();if(k==='speak'&&!prefs.speak)quiet()};
}
const synth=window.speechSynthesis;
function voices(){
 ui.voice.replaceChildren(new Option('Español predeterminado',''));
 for(const v of synth.getVoices().filter(v=>v.lang.startsWith('es')))ui.voice.add(new Option(v.name+(v.localService?' · local':' · en línea'),v.voiceURI));
 ui.voice.value=prefs.voice||'';
}
if(synth){voices();synth.onvoiceschanged=voices}
ui.voice.onchange=()=>{prefs.voice=ui.voice.value;persist()};
function quiet(){speech=null;synth?.cancel();if(!busy&&!recognition)phase()}
function say(text){
 quiet();
 if(!synth){notice('Síntesis de voz no disponible.');return}
 const u=new SpeechSynthesisUtterance(text.slice(0,3500));speech=u;u.lang='es-ES';
 u.voice=synth.getVoices().find(v=>v.voiceURI===prefs.voice)||synth.getVoices().find(v=>v.localService&&v.lang.startsWith('es'))||null;
 u.onend=u.onerror=e=>{if(speech===u){speech=null;phase();if(e.error)notice('No se pudo reproducir la voz.')}};
 phase('reply');synth.speak(u);
}
ui.test.onclick=()=>{if(!busy&&!window.inCall)say('A su servicio, señor.')};
ui.talk.onclick=()=>{
 if(window.inCall){show('Llamadas');return}
 if(busy)return;
 if(speech)return quiet();
 if(recognition)return recognition.stop();
 show('Chat');
 const Speech=window.SpeechRecognition||window.webkitSpeechRecognition;
 if(!Speech)return notice('Este navegador no ofrece dictado. Puedes escribir la pregunta.');
 if(!prefs.consent&&!confirm('El navegador puede enviar audio a su proveedor para transcribirlo. ¿Activar el dictado?'))return;
 prefs.consent=true;persist();
 const mic=new Speech();recognition=mic;mic.lang='es-ES';
 mic.onresult=e=>{
  if(recognition!==mic)return;
  const heard=e.results[0][0].transcript.trim();
  if(!ui.prompt.value.trim()&&window.phoneCommand(heard))return;
  ui.prompt.value=(ui.prompt.value+' '+heard).trim().slice(0,8000);
 };
 mic.onerror=e=>{if(e.error!=='aborted')notice('Dictado interrumpido. Comprueba el permiso de micrófono y el servicio de voz.')};
 mic.onend=()=>{if(recognition===mic){recognition=null;if(!busy)phase()}};
 try{mic.start();phase('listen')}catch{recognition=null;phase();notice('No se pudo abrir el micrófono.')}
};
ui.send.onsubmit=async e=>{
 e.preventDefault();
 const prompt=ui.prompt.value.trim();if(window.inCall){show('Llamadas');return}if(busy||!prompt)return;
 if(window.phoneCommand(prompt)){ui.prompt.value='';return}
 if(!ui.model.value)return notice('Abre Ollama con un modelo local y pulsa Actualizar modelos en Ajustes.');
 recognition?.abort();quiet();notice();busy=true;phase('think');chat();
 let s=current();let error='';
 try{
  const memory=prefs.share?db.entries.filter(x=>x.type==='Memoria').map(x=>x.text).join('\n').slice(0,6000):'';
  const {answer}=await request('/chat',{prompt,model:ui.model.value,memory,light:prefs.light,history:s?.turns.slice(-8)||[]});
  if(!s)s={id:crypto.randomUUID(),turns:[]};
  s.turns.push({role:'user',content:prompt},{role:'assistant',content:answer});s.time=Date.now();
  db.sessions=[s,...db.sessions.filter(x=>x!==s)];db.selected=s.id;ui.prompt.value='';persist();
  phase('reply');if(prefs.speak&&!window.inCall)say(answer);
 }catch(e){error=e.message}
 finally{
  busy=false;chat();
  if(error){phase();notice(error)}
  else if(!speech)setTimeout(()=>{if(!busy&&!recognition&&!speech&&!window.inCall)phase()},1600);
 }
};
ui.prompt.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();ui.send.requestSubmit()}};
ui.new.onclick=()=>openChat(null);ui.search.oninput=historyList;
for(const p of pages)button(document.querySelector('nav'),p,()=>show(p));
show('Chat');refresh();window.addEventListener("DOMContentLoaded",checkTime);setInterval(checkTime,1000);document.addEventListener('visibilitychange',checkTime);
