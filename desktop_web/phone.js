(()=>{
'use strict';
const area=document.createElement('details');
area.id='phone';
area.innerHTML=`
<summary>Teléfono · SIM del móvil</summary>
<p>Usa tu tarifa móvil. Selecciona un contacto o escribe un número.</p>
<form id="numberForm">
<label>Número<input type="tel" id="number" placeholder="+34 …" maxlength="32" required></label>
<button class="accept">Revisar llamada</button>
</form>
<p id="info" role="status"></p>
<details><summary>Contactos de JARVIS</summary>
<form id="addContact">
<label>Nombre o alias<input id="alias" maxlength="42" required placeholder="Mamá"></label>
<label>Teléfono<input type="tel" id="mobile" maxlength="32" required></label>
<button>Guardar contacto</button>
</form><small>Solo en este navegador. No se sincronizan con el teléfono ni se envían a la IA.</small>
</details><div id="book"></div>
<p>Prueba «Jarvis, llama a mamá» en el chat o durante una conversación de voz con JARVIS.</p>`;
const dialog=document.createElement('dialog');
dialog.id='confirmPhone';
dialog.innerHTML=`<h2>Confirmar llamada</h2><strong id="who"></strong>
<p>Windows usará tu marcador predeterminado. Puede llamar de inmediato y aplicar tu tarifa.</p>
<a id="dialer">Llamar</a>
<button id="back" autofocus>Cancelar</button>
<button id="openPhone">Copiar y abrir Enlace Móvil</button>
<p role="status" id="result"></p>`;
const get=id=>document.getElementById(id);
get('callPanel').append(area);
document.body.append(dialog);
const shortcuts=el('div','',get('chat'));
shortcuts.id='quickCalls';
get('chat').prepend(shortcuts);
function setup(name=''){
 show('Llamadas');area.open=true;
 const form=get('addContact');
 form.parentElement.open=true;
 get('alias').value=name;get('mobile').value='';
 get('info').textContent=name?'Guarda su número una vez para llamar por nombre.':'';
 get(name?'mobile':'alias').focus();
 form.scrollIntoView({block:'center'});
}
const storage='jarvis.phone.v1';
let contacts=JSON.parse(localStorage.getItem(storage)||'[]'),target='';
const norm=s=>s.trim().toLocaleLowerCase('es').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/\s+/g,' ');
function validate(text){
 const n=text.replace(/[ ().-]/g,'');
 return /^(?:\+[1-9]\d{7,14}|\d{9,15})$/.test(n)?n:'';
}
function render(){
 const book=get('book');book.replaceChildren();
 shortcuts.replaceChildren();
 button(shortcuts,'＋ Contacto',()=>setup());
 button(shortcuts,'Marcar número',()=>{show('Llamadas');area.open=true;get('number').focus()});
 for(const c of contacts){
  button(shortcuts,'☎ '+c.alias,()=>{if(busy||window.inCall)return notice('Termina primero la conversación activa.');review(c.number,c.alias)});
  const row=el('div','',book);
  button(row,c.alias+' · '+c.number,()=>review(c.number,c.alias));
  button(row,'Eliminar',()=>{
   if(!confirm('¿Eliminar el contacto '+c.alias+'?'))return;
   save(contacts.filter(x=>x!==c));
  });
 }
}
function save(list){
 try{localStorage.setItem(storage,JSON.stringify(list));contacts=list;render();return true}
 catch{get('info').textContent='No se pudo guardar en el navegador.';return false}
}
function review(raw,alias=''){
 get('info').textContent='';
 if(window.inCall||busy){get('info').textContent='Termina primero la conversación activa.';return}
 target=validate(raw);
 if(!target){get('info').textContent='Revisa el número. Usa 9 a 15 cifras o formato internacional con +.';return}
 get('who').textContent=(alias?alias+' · ':'')+target;
 get('dialer').href='tel:'+target;
 get('result').textContent='';
 dialog.showModal();
}
get('back').onclick=()=>dialog.close();
dialog.onclose=()=>{if(dialog.open)return;get('dialer').removeAttribute('href');target=''};
get('dialer').onclick=e=>{
 if(!target||window.inCall||!e.isTrusted){e.preventDefault();return}
 get('result').textContent='Revisa qué aplicación ha elegido Windows. Si no se abre, usa Enlace Móvil.';
};
get('openPhone').onclick=async e=>{
 if(!target||window.inCall||!e.isTrusted)return;
 const number=target,button=e.currentTarget;
 button.disabled=true;
 try{
  await navigator.clipboard.writeText(number);
  if(!dialog.open||number!==target)return;
  get('result').textContent='Número copiado. Abriendo Enlace Móvil…';
  const res=await fetch('/phone-link',{method:'POST',headers:{'Content-Type':'application/json','X-Jarvis-Desktop':'phone'},body:'{"open":true}'});
  const data=await res.json();
  if(dialog.open&&target===number)get('result').textContent=res.ok?'En Llamadas, pega el número con Ctrl+V, revísalo y pulsa llamar.':data.error||'Abre Enlace Móvil desde Inicio.';
 }catch{get('result').textContent='Copia el número manualmente y abre Enlace Móvil → Llamadas.'}
 finally{button.disabled=false}
};
get('numberForm').onsubmit=e=>{e.preventDefault();review(get('number').value)};
get('addContact').onsubmit=e=>{
 e.preventDefault();
 const alias=get('alias').value.trim(),number=validate(get('mobile').value);
 if(!number||!/[a-záéíóúüñ]/i.test(alias)){get('info').textContent='Revisa el nombre y el número.';return}
 const rest=contacts.filter(c=>norm(c.alias)!==norm(alias));
 if(rest.length!==contacts.length&&!confirm('¿Sustituir el teléfono de '+alias+'?'))return;
 if(save([...rest,{alias,number}])){
  get('info').textContent='Contacto guardado.';e.target.reset();
 }
};
window.phoneCommand=(phrase,before)=>{
 const m=phrase.trim().match(/^(?:(?:hey |ey )?jarvis[,\s]+)?(?:llama|llamar|marca|marcar)(?:\s+(?:a|al))?\s+(.+?)\s*[.!?]*$/i);
 if(!m)return false;
 before?.();show('Llamadas');area.open=true;
 const c=contacts.find(item=>norm(item.alias)===norm(m[1]));
 if(c)review(c.number,c.alias);
 else if(validate(m[1]))review(m[1]);
 else if(m[1].length<=42&&/^[a-záéíóúüñ ]+$/i.test(m[1]))setup(m[1]);
 else get('info').textContent='No encuentro ese destino exacto. Añade el contacto o escribe el número.';
 return true;
};
render();
})();
